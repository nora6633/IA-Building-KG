"""
graphrag.py - GraphRAG over the ontology-guided KG (kg/kg.graphml). Offline, no LLM needed.

Pipeline (every step is printed by demo.py):
 1. ENTITY LINKING   question -> KG entities, using the alias table (kg/alias_table.csv) and node names
                     (exact, longest match first) + fuzzy match (difflib) for near-misses;
                     class words ("department", "tag", ...) -> ontology classes.
 2. RELATION CHOICE  keywords -> ontology relations to follow (e.g. "approves" -> approves,
                     "clicks" -> leadsTo); each question pattern also declares the relation path it needs.
 3. RETRIEVAL        k-hop subgraph (k=4) around the linked entities, following ONLY the chosen relations.
 4. REASONING        a graph pattern on the subgraph (relation path + class filters from the ontology,
                     incl. inferred edges such as hasMember and affiliatedWith); counting and shortest paths
                     are done by code, not guessed.
 5. ANSWER           an English answer built from the triples on the path, each triple with its source file.

The question patterns (who-directs, count-members, project-chain, policy-roles, tour-path, floor) are
parameterized by the linked entities, so they work for other entities of the same kind
(e.g. "Who directs TACC?" or "How many members does TWISC@NTUST have?"). Anything else falls back to
"show the most relevant triples of the retrieved subgraph".
"""
import csv
import difflib
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kg"))
from build_kg import load_kg  # noqa: E402

CLASS_WORDS = [  # question word -> ontology class (used as a filter)
    (r"\bdepartments?\b", "Department"), (r"\buniversit(y|ies)\b", "University"),
    (r"\bunits?\b", "Organization"), (r"\b(members?|researchers?|people|professors?|persons?)\b", "Person"),
    (r"\brooms?\b|\bpanoramas?\b", "VRPanorama"), (r"\btags?\b", "VRTag"), (r"\bfloors?\b", "Floor"),
    (r"\bprojects?\b", "Project"), (r"\bpolic(y|ies)\b", "Policy"), (r"\brules?\b", "PolicyRule"),
    (r"\bdocuments?\b", "Document"), (r"\bevents?\b|\bworkshops?\b|\bforums?\b", "Event"),
]
REL_WORDS = [  # question word -> relations worth following
    (r"direct", ["directs", "memberOf"]),
    (r"member|belong|researcher", ["memberOf", "hasMember"]),
    (r"department|universit|affiliat", ["memberOf", "subOrganizationOf", "affiliatedWith"]),
    (r"project|integrated|team", ["conductedBy", "fundedBy"]),
    (r"approv", ["approves"]), (r"review", ["reviews"]),
    (r"support|responsib|handle|assign|unit", ["responsibleFor"]),
    (r"backup|control|rule|polic", ["hasTopic", "ruleOf"]),
    (r"click|reach|entrance|hotspot", ["leadsTo"]),
    (r"\btag|room|\bVR\b|tour", ["hasTag", "tagIn", "talksAbout", "depicts", "panoramaOf"]),
    (r"floor|located|where|building", ["locatedIn", "containedInPlace"]),
    (r"partner", ["partnerOf", "partnerCenterOf"]), (r"fund|pay", ["fundedBy"]),
    (r"topic|about", ["hasTopic", "talksAbout"]),
]
K_HOPS = 4


class GraphRAG:
    def __init__(self):
        self.G = load_kg()
        self.aliases = []                                    # (alias text, entity id)
        with open(ROOT / "kg" / "alias_table.csv") as fh:
            for r in csv.DictReader(fh):
                if "|" not in r["alias"]:
                    self.aliases.append((r["alias"], r["canonical_id"]))
        for n, d in self.G.nodes(data=True):
            for key in ("name", "nameZh"):
                if d.get(key) and not d["cls"].startswith(("VR", "Single", "Multi", "Video", "Image", "Web", "PDF")):
                    self.aliases.append((str(d[key]), n))
        self.aliases = sorted(set(self.aliases), key=lambda a: -len(a[0]))

    # ------------------------------------------------------------------ helpers
    def name(self, n):
        d = self.G.nodes[n]
        zh = d.get("nameZh")
        return d.get("name", n) + (f" ({zh})" if zh and zh not in d.get("name", "") else "")

    def is_a(self, n, cls):
        return cls in self.G.nodes[n].get("classes", "").split("|")

    def out(self, n, p, g=None):
        g = g or self.sub
        return sorted({v for _, v, k in g.out_edges(n, keys=True) if k == p}) if n in g else []

    def inn(self, n, p, g=None):
        g = g or self.sub
        return sorted({u for u, _, k in g.in_edges(n, keys=True) if k == p}) if n in g else []

    def triple(self, s, p, o):
        e = self.G.edges[s, o, p]
        return {"s": s, "p": p, "o": o, "s_name": self.name(s), "o_name": self.name(o),
                "source": e.get("source", ""), "method": e.get("method", ""), "rule": e.get("rule", "")}

    # ------------------------------------------------------------------ 1. linking
    def link(self, q):
        found, taken = [], []
        for alias, eid in self.aliases:                      # exact, longest first, no overlaps
            if re.search(r"[一-鿿]", alias):
                spans = [(m.start(), m.end()) for m in re.finditer(re.escape(alias), q)]
            else:
                pat = r"(?<![A-Za-z0-9@])" + re.escape(alias) + r"s?(?![A-Za-z0-9@])"
                spans = [(m.start(), m.end()) for m in re.finditer(pat, q, re.I)]
            for a, b in spans:
                if not any(a < y and x < b for x, y in taken):
                    taken.append((a, b))
                    if eid not in [f[0] for f in found]:
                        found.append((eid, q[a:b], "alias"))
        words = re.findall(r"[A-Za-z@.&'-]+", q)                # fuzzy: word windows vs. longer aliases
        long_aliases = {a: e for a, e in self.aliases if len(a) >= 10 and not re.search(r"[一-鿿]", a)}
        for n in range(6, 1, -1):
            for i in range(len(words) - n + 1):
                win = " ".join(words[i:i + n])
                if any(win.lower() in q[x:y].lower() for x, y in taken):
                    continue
                m = difflib.get_close_matches(win, list(long_aliases), n=1, cutoff=0.9)
                if m and long_aliases[m[0]] not in [f[0] for f in found]:
                    found.append((long_aliases[m[0]], win, f"fuzzy~'{m[0]}'"))
                    pos = q.find(win)
                    taken.append((pos, pos + len(win)))
        classes = [c for pat, c in CLASS_WORDS if re.search(pat, q, re.I)]
        return {"entities": found, "classes": classes}

    # ------------------------------------------------------------------ 3. retrieval
    def retrieve(self, seeds, relations):
        """k-hop subgraph around the seeds, following only the chosen relations (both directions)."""
        keep, seen, frontier = set(), set(seeds), deque((s, 0) for s in seeds)
        while frontier:
            n, d = frontier.popleft()
            if d == K_HOPS:
                continue
            for u, v, k in list(self.G.out_edges(n, keys=True)) + list(self.G.in_edges(n, keys=True)):
                if k in relations:
                    keep.add((u, v, k))
                    m = v if u == n else u
                    if m not in seen:
                        seen.add(m)
                        frontier.append((m, d + 1))
        sub = nx.MultiDiGraph()
        sub.add_nodes_from(seen)
        for u, v, k in keep:
            sub.add_edge(u, v, key=k)
        return sub

    # ------------------------------------------------------------------ 4. question patterns
    def patterns(self):
        return [
            ("tour-path", self.p_tour, ["talksAbout", "tagIn", "hasTag", "depicts", "hasTopic", "ruleOf", "responsibleFor"],
             lambda q, L: re.search(r"\bclicks?\b", q, re.I) or ("VRTag" in L["classes"] and "VRPanorama" in L["classes"])),
            ("policy-roles", self.p_policy, ["ruleOf", "hasTopic", "responsibleFor", "approves", "reviews"],
             lambda q, L: re.search(r"approv|support|responsib|review|handle", q, re.I)
             and (self.linked(L, "Policy") or self.linked(L, "Topic"))),
            ("project-chain", self.p_project, ["fundedBy", "conductedBy", "subOrganizationOf", "memberOf", "hasMember"],
             lambda q, L: "Project" in L["classes"] and any(self.inn(e, "fundedBy", self.G) for e in self.linked(L, "Organization"))),
            ("count-members", self.p_count, ["hasMember", "memberOf"],
             lambda q, L: re.search(r"how many", q, re.I) and "Person" in L["classes"] and self.linked(L, "Organization")),
            ("who-directs", self.p_director, ["directs", "memberOf", "affiliatedWith", "subOrganizationOf"],
             lambda q, L: re.search(r"direct", q, re.I) and self.linked(L, "Organization")),
            ("floor", self.p_floor, ["locatedIn", "containedInPlace"],
             lambda q, L: re.search(r"\bfloor", q, re.I) and self.linked(L, "Organization")),
        ]

    def linked(self, L, cls):
        return [e for e, _, _ in L["entities"] if self.is_a(e, cls)]

    def p_director(self, q, L):
        paths, ev, lines = [], [], []
        for org in self.linked(L, "Organization"):
            for p in self.inn(org, "directs"):
                ev.append(self.triple(p, "directs", org))
                depts = [d for d in self.out(p, "memberOf") if self.is_a(d, "Department")]
                unis = [u for u in self.out(p, "affiliatedWith") if self.is_a(u, "University")]
                for d in depts:
                    ev.append(self.triple(p, "memberOf", d))
                    for u in self.out(d, "subOrganizationOf"):
                        ev.append(self.triple(d, "subOrganizationOf", u))
                        paths.append([org, "<-directs-", p, "-memberOf->", d, "-subOrganizationOf->", u])
                for u in unis:
                    ev.append(self.triple(p, "affiliatedWith", u))
                    paths.append([p, "-affiliatedWith->", u, "   (inferred by R3)"])
                title = self.G.nodes[p].get("title", "")
                lines.append(f"{self.name(p)} ({title}) directs {self.name(org)}. Department: "
                             f"{', '.join(self.name(d) for d in depts) or 'not stated'}; university: "
                             f"{', '.join(self.name(u) for u in unis) or 'not stated'} "
                             f"(affiliatedWith is inferred by rule R3: memberOf + subOrganizationOf).")
        return lines, paths, ev

    def p_count(self, q, L):
        paths, ev, lines = [], [], []
        orgs = sorted(self.linked(L, "Organization"), key=lambda o: -len(self.out(o, "hasMember")))
        org = orgs[0]
        members = [p for p in self.out(org, "hasMember") if self.is_a(p, "Person")]
        groups = defaultdict(list)
        for p in members:
            ds = [d for d in self.out(p, "memberOf") if self.is_a(d, "Department")]
            ev.append(self.triple(org, "hasMember", p))
            for d in ds:
                ev.append(self.triple(p, "memberOf", d))
            groups[ds[0] if ds else None].append(p)
        asked = [d for d in self.linked(L, "Department")]
        for d in asked + [d for d in groups if d not in asked and d is not None] + [None]:
            if d in groups:
                who = ", ".join(self.G.nodes[p]["name"] for p in groups[d])
                label = self.name(d) if d else "no department listed"
                lines.append(f"{label}: {len(groups[d])} ({who})")
                if d:
                    paths.append([org, "-hasMember->", f"{len(groups[d])} Persons", "-memberOf->", d])
        ranks = defaultdict(int)
        for p in members:
            ranks[self.G.nodes[p]["cls"]] += 1
        lines.insert(0, f"{self.name(org)} has {len(members)} members (hasMember, inverse of memberOf, rule R2).")
        lines.append("By class (class hierarchy): " + ", ".join(f"{k} {v}" for k, v in sorted(ranks.items())))
        return lines, paths, ev

    def p_project(self, q, L):
        paths, ev, lines = [], [], []
        funders = [o for o in self.linked(L, "Organization") if self.inn(o, "fundedBy")]
        unis = self.linked(L, "University")
        member_orgs = [o for o in self.linked(L, "Organization") if self.out(o, "hasMember") and o not in funders]
        want_dept = "Department" in L["classes"]
        for f in funders:
            for proj in self.inn(f, "fundedBy"):
                if not self.is_a(proj, "Project"):
                    continue
                for unit in self.out(proj, "conductedBy"):
                    if want_dept and not self.is_a(unit, "Department"):
                        continue
                    if unis and not set(self.out(unit, "subOrganizationOf")) & set(unis):
                        continue
                    ev += [self.triple(proj, "fundedBy", f), self.triple(proj, "conductedBy", unit)]
                    for u in set(self.out(unit, "subOrganizationOf")) & set(unis):
                        ev.append(self.triple(unit, "subOrganizationOf", u))
                    line = f"{self.name(unit)} runs the {self.name(f)} project '{self.name(proj)}'."
                    base = [f, "<-fundedBy-", proj, "-conductedBy->", unit]
                    for mo in member_orgs:
                        ms = [p for p in self.inn(unit, "memberOf") if mo in self.out(p, "memberOf")]
                        for p in ms:
                            ev += [self.triple(p, "memberOf", unit), self.triple(p, "memberOf", mo)]
                        line += (f" {len(ms)} {self.name(mo)} members belong to it: "
                                 f"{', '.join(self.G.nodes[p]['name'] for p in ms)}.")
                        paths.append(base + ["<-memberOf-", f"{len(ms)} Persons", "-memberOf->", mo])
                    if not member_orgs:
                        paths.append(base)
                    lines.append(line)
        if funders and any("rule" == t["method"] for t in ev if t["p"] == "fundedBy"):
            lines.append("Note: 'fundedBy' is a rule-based link (the sources list the project as a TACC integrated "
                         "project but do not name the funder directly).")
        return lines, paths, ev

    def p_policy(self, q, L):
        paths, ev, lines = [], [], []
        topics = self.linked(L, "Topic")
        policies = self.linked(L, "Policy") or sorted({self.out(r, "ruleOf")[0] for t in topics
                                                      for r in self.inn(t, "hasTopic") if self.is_a(r, "PolicyRule")})
        for pol in policies:
            rules = [r for t in topics for r in self.inn(t, "hasTopic")
                     if self.is_a(r, "PolicyRule") and pol in self.out(r, "ruleOf")]
            for r in sorted(set(rules)):
                t = [x for x in self.out(r, "hasTopic") if x in topics]
                units = self.inn(r, "responsibleFor")
                ev += [self.triple(r, "ruleOf", pol)] + [self.triple(r, "hasTopic", x) for x in t] + \
                      [self.triple(u, "responsibleFor", r) for u in units]
                for u in units:
                    paths.append([t[0], "<-hasTopic-", r, "-ruleOf->", pol, "  and  ", u, "-responsibleFor->", r])
                lines.append(f"Rule {self.G.nodes[r]['ruleNumber']} ('{self.G.nodes[r]['description']}', topic "
                             f"{', '.join(self.name(x) for x in t)}) -> responsible unit: "
                             f"{', '.join(self.name(u) for u in units) or 'not stated'}.")
            for a in self.inn(pol, "approves"):
                ev.append(self.triple(a, "approves", pol))
                paths.append([a, "-approves->", pol])
                lines.append(f"{self.name(a)} approves {self.name(pol)}.")
            for rv in self.inn(pol, "reviews"):
                ev.append(self.triple(rv, "reviews", pol))
                lines.append(f"{self.name(rv)} reviews it first.")
        if any(t["p"] == "responsibleFor" and t["method"] == "rule" for t in ev):
            lines.append("Note: unit -> rule-number links are a MANUAL MAPPING (method=rule).")
        return lines, paths, ev

    def p_tour(self, q, L):
        paths, ev, lines = [], [], []
        T = nx.DiGraph([(u, v) for u, v, k in self.G.edges(keys=True) if k == "leadsTo"])  # whole tour
        targets = [e for e, _, _ in L["entities"] if not self.is_a(e, "VRPanorama") and not self.is_a(e, "Topic")]
        for t in self.linked(L, "Topic"):                    # topic -> rule (with a responsible unit) -> document
            for r in self.inn(t, "hasTopic"):
                if self.is_a(r, "PolicyRule") and self.inn(r, "responsibleFor"):
                    doc = self.out(r, "ruleOf")[0]
                    unit = self.inn(r, "responsibleFor")[0]
                    ev += [self.triple(r, "hasTopic", t), self.triple(r, "ruleOf", doc), self.triple(unit, "responsibleFor", r)]
                    paths.append([t, "<-hasTopic-", r, "-ruleOf->", doc, "  and  ", unit, "-responsibleFor->", r])
                    targets.append(doc)
        entr = [r for r in sorted(T.nodes) if "entrance" in self.G.nodes[r].get("name", "").lower()]
        start = ([e for e, _, _ in L["entities"] if self.is_a(e, "VRPanorama")] or entr or ["R1"])[0]
        for doc in dict.fromkeys(targets):
            hits = [(tg, self.out(tg, "tagIn")[0]) for tg in self.inn(doc, "talksAbout")]
            hits += [(None, r) for r in self.inn(doc, "depicts")]
            for tg, room in hits:
                path = nx.shortest_path(T, start, room)
                if tg:
                    ev += [self.triple(tg, "talksAbout", doc), self.triple(tg, "tagIn", room)]
                    paths.append([room, "-hasTag->", tg, "-talksAbout->", doc])
                else:
                    ev.append(self.triple(room, "depicts", doc))
                ev += [self.triple(a, "leadsTo", b) for a, b in zip(path, path[1:])]
                walk = []
                for a in path:
                    walk += [a, "-leadsTo->"]
                paths.append(walk[:-1])
                via = f"tag {tg} ({self.G.nodes[tg]['tagType']})" if tg else "the panorama itself (depicts)"
                lines.append(f"{self.name(room)} shows {self.name(doc)} through {via}. From the entrance panorama "
                             f"{start} it takes {len(path) - 1} clicks: {' -> '.join(path)}.")
        return lines, paths, ev

    def p_floor(self, q, L):
        paths, ev, lines = [], [], []
        for org in self.linked(L, "Organization"):
            for fl in [f for f in self.out(org, "locatedIn") if self.is_a(f, "Floor")]:
                ev.append(self.triple(org, "locatedIn", fl))
                others = [o for o in self.inn(fl, "locatedIn") if o != org]
                for o in others:
                    ev.append(self.triple(o, "locatedIn", fl))
                    paths.append([org, "-locatedIn->", fl, "<-locatedIn-", o])
                lines.append(f"{self.name(org)} is on {self.name(fl)}; also on that floor: "
                             f"{', '.join(self.name(o) for o in others) or 'nothing else'}.")
        return lines, paths, ev

    def fallback(self, seeds, rels, q):
        """No pattern matched: rank the retrieved triples (touches a seed / relation word in question)."""
        scored = []
        for u, v, k in self.sub.edges(keys=True):
            score = (u in seeds) + (v in seeds) + (k in rels)
            scored.append((score, u, k, v))
        scored.sort(key=lambda x: -x[0])
        ev = [self.triple(u, k, v) for _, u, k, v in scored[:10]]
        lines = ["No question pattern matched; most relevant facts in the retrieved subgraph:"] + \
                [f"{t['s_name']} --{t['p']}--> {t['o_name']}" for t in ev]
        return lines, [], ev

    # ------------------------------------------------------------------ main entry
    def answer(self, q):
        L = self.link(q)
        seeds = [e for e, _, _ in L["entities"]]
        rels = sorted({r for pat, rs in REL_WORDS if re.search(pat, q, re.I) for r in rs})
        chosen = None
        for name, fn, need, cond in self.patterns():
            if seeds and cond(q, L):
                chosen = (name, fn, need)
                break
        relations = sorted(set(rels) | set(chosen[2] if chosen else []))
        self.sub = self.retrieve(seeds, relations)
        if chosen:
            lines, paths, ev = chosen[1](q, L)
        else:
            lines, paths, ev = self.fallback(seeds, rels, q)
        if not lines:                     # pattern fits, but the KG has no such fact: say so, do not guess
            lines, paths, ev = self.fallback(seeds, rels, q)
            lines[0] = (f"The KG has no facts for the '{chosen[0]}' pattern about "
                        f"{', '.join(self.name(e) for e in seeds)} (the sources do not say). Related facts:")
            chosen = None
        seen, evidence = set(), []
        for t in ev:
            if (t["s"], t["p"], t["o"]) not in seen:
                seen.add((t["s"], t["p"], t["o"]))
                evidence.append(t)
        return {"method": "GraphRAG (ontology-guided KG)",
                "linking": L, "relations": relations, "pattern": chosen[0] if chosen else "fallback",
                "subgraph": (self.sub.number_of_nodes(), self.sub.number_of_edges()),
                "paths": [[self.G.nodes[x].get("name", x) if x in self.G else x for x in p] for p in paths],
                "path_ids": paths, "evidence": evidence, "answer": " ".join(lines)}


if __name__ == "__main__":
    r = GraphRAG().answer(" ".join(sys.argv[1:]) or "Who directs TWISC@NTUST?")
    print(r["pattern"], r["linking"], r["subgraph"])
    for p in r["path_ids"]:
        print("PATH:", " ".join(p))
    print("ANSWER:", r["answer"])
