"""
queries.py - example queries over the KG (class hierarchy + relations, incl. multi-hop),
and a check that the 5 evaluation questions (Q1-Q5) can be answered from the KG.

Writes kg/queries.md (each query, how it uses the ontology, and its result).
Exit code 1 if an expected value cannot be computed from the KG.

Run:  .venv/bin/python kg/queries.py
"""
import sys
from collections import defaultdict
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kg"))
from build_kg import load_kg  # noqa: E402

G = load_kg()


# ---------------------------------------------------------------------------
# tiny query helpers
# ---------------------------------------------------------------------------
def name(n):
    d = G.nodes[n]
    zh = d.get("nameZh")
    return f"{d.get('name', n)}" + (f" ({zh})" if zh and zh != d.get("name") else "")


def instances(cls):
    """All instances of cls INCLUDING its sub-classes (uses the closed 'classes' attribute)."""
    return sorted(n for n, d in G.nodes(data=True) if cls in d.get("classes", "").split("|"))


def out(n, pred):
    return sorted({v for _, v, k in G.out_edges(n, keys=True) if k == pred})


def inn(n, pred):
    return sorted({u for u, _, k in G.in_edges(n, keys=True) if k == pred})


def edge_source(u, v, pred):
    return G.edges[u, v, pred].get("source", "")


def is_a(n, cls):
    return cls in G.nodes[n].get("classes", "").split("|")


# ---------------------------------------------------------------------------
# 6 example queries
# ---------------------------------------------------------------------------
def q_all_professors():
    rows = defaultdict(list)
    for p in instances("Professor"):
        rows[G.nodes[p]["cls"]].append(name(p))
    return rows


def q_web_tags():
    return {"all VRTags": [f"{t} ({G.nodes[t]['cls']}) in {out(t, 'tagIn')[0]}" for t in instances("VRTag")],
            "WebTag only": [f"{t}: {name(t)}" for t in instances("WebTag")]}


def q_research_centers_in_building():
    res = []
    for o in instances("ResearchCenter"):
        if "IA_Building" in out(o, "locatedIn"):      # (o locatedIn IA_Building) is inferred by R4
            floor = [f for f in out(o, "locatedIn") if is_a(f, "Floor")]
            res.append(f"{name(o)} - floor {', '.join(G.nodes[f]['floorNumber'] for f in floor)}")
    return res


def q_everything_in_building():
    """Transitive part-of (R1): all places inside IA_Building, at any depth."""
    return sorted(name(p) for p in inn("IA_Building", "containedInPlace") if not is_a(p, "Floor"))


def q_tacc_projects_by_ntust():
    """Multi-hop: TACC <-fundedBy- Project -conductedBy-> Unit -subOrganizationOf-> NTUST ; Unit <-memberOf- Person -memberOf-> TWISC@NTUST"""
    res = []
    for proj in inn("TACC", "fundedBy"):
        for unit in out(proj, "conductedBy"):
            if "NTUST" in out(unit, "subOrganizationOf"):
                twisc = [p for p in inn(unit, "memberOf") if "TWISC_NTUST" in out(p, "memberOf")]
                res.append((name(unit), name(proj), [name(p) for p in twisc]))
    return res


def q_tags_about_cybersecurity_entities():
    """Multi-hop with class hierarchy: VR rooms whose tags (or the panorama itself) point to a
    cybersecurity organization or a document/topic about cybersecurity."""
    res = []
    for room in instances("VRPanorama"):
        for t in out(room, "hasTag"):
            for x in out(t, "talksAbout"):
                res.append(f"{room} --hasTag--> {t} --talksAbout--> {name(x)} [{G.nodes[x]['cls']}]")
        for x in out(room, "depicts"):
            res.append(f"{room} --depicts--> {name(x)} [{G.nodes[x]['cls']}]")
    return res


# ---------------------------------------------------------------------------
# Q1-Q5 (+ spare): compute the answers from the KG and compare with the expected values
# ---------------------------------------------------------------------------
def answers():
    a = {}
    # Q1
    d = inn("TWISC_NTUST", "directs")[0]
    dept = [x for x in out(d, "memberOf") if is_a(x, "Department")]
    uni = [x for x in out(d, "affiliatedWith") if is_a(x, "University")]
    a["Q1"] = dict(director=name(d), title=G.nodes[d]["title"], department=[name(x) for x in dept],
                   university=[name(x) for x in uni],
                   path=f"{d} -directs-> TWISC_NTUST; {d} -memberOf-> {dept[0]} -subOrganizationOf-> {uni[0]} (=> affiliatedWith, R3)")
    # Q2
    members = [p for p in out("TWISC_NTUST", "hasMember") if is_a(p, "Person")]   # hasMember from R2
    by_dept = defaultdict(list)
    for p in members:
        ds = [x for x in out(p, "memberOf") if is_a(x, "Department")]
        by_dept[name(ds[0]) if ds else "(no department listed)"].append(G.nodes[p]["name"])
    a["Q2"] = dict(total=len(members), by_department={k: len(v) for k, v in by_dept.items()}, members=dict(by_dept))
    # Q3
    res = q_tacc_projects_by_ntust()
    a["Q3"] = dict(department=[r[0] for r in res], project=[r[1] for r in res], twisc_members=[len(r[2]) for r in res])
    # Q4
    tech = [r for r in inn("Topic_TechnicalControls", "hasTopic") + inn("Topic_Backup", "hasTopic") if is_a(r, "PolicyRule")]
    units = sorted({u for r in tech for u in inn(r, "responsibleFor")})
    a["Q4"] = dict(rules=[f"rule {G.nodes[r]['ruleNumber']}: {G.nodes[r]['description']}" for r in tech],
                   unit=[name(u) for u in units],
                   approves=[name(x) for x in inn("NTUST_ISP", "approves")],
                   reviews=[name(x) for x in inn("NTUST_ISP", "reviews")])
    # Q5
    docs = {out(r, "ruleOf")[0] for r in inn("Topic_Backup", "hasTopic") if inn(r, "responsibleFor") and is_a(r, "PolicyRule")}
    tour = nx.DiGraph([(u, v) for u, v, k in G.edges(keys=True) if k == "leadsTo"])
    q5 = []
    for doc in docs:
        for t in inn(doc, "talksAbout"):
            room = out(t, "tagIn")[0]
            path = nx.shortest_path(tour, "R1", room)
            q5.append(dict(document=name(doc), tag=name(t), room=name(room), clicks=len(path) - 1, path=" -> ".join(path)))
    a["Q5"] = q5
    # spare
    fl = [f for f in out("TWISC_NTUST", "locatedIn") if is_a(f, "Floor")][0]
    a["Spare"] = dict(floor=G.nodes[fl]["floorNumber"],
                      others_on_floor=[name(o) for o in inn(fl, "locatedIn") if o != "TWISC_NTUST"])
    return a


EXPECTED = [  # (check description, function on answers) - the values given in the task, NOT used to compute answers
    ("Q1 director is 查士朝", lambda a: a["Q1"]["director"] == "查士朝"),
    ("Q1 department = Information Management", lambda a: a["Q1"]["department"] == ["Dept. of Information Management (資訊管理系)"]),
    ("Q1 university = NTUST", lambda a: a["Q1"]["university"] == ["NTUST"]),
    ("Q2 IM members = 8 (incl. director)", lambda a: a["Q2"]["by_department"].get("Dept. of Information Management (資訊管理系)") == 8),
    ("Q2 CSIE members = 5", lambda a: a["Q2"]["by_department"].get("Dept. of Computer Science and Information Engineering (資訊工程系)") == 5),
    ("Q2 members without department = 1", lambda a: a["Q2"]["by_department"].get("(no department listed)") == 1),
    ("Q3 department = Information Management, 8 members", lambda a: a["Q3"]["department"] == ["Dept. of Information Management (資訊管理系)"] and a["Q3"]["twisc_members"] == [8]),
    ("Q4 unit = Computer and Information Center", lambda a: a["Q4"]["unit"] == ["Computer and Information Center (電子計算機中心)"]),
    ("Q4 approved by the President", lambda a: a["Q4"]["approves"] == ["President of NTUST (校長)"]),
    ("Q5 room R5, 3 clicks", lambda a: len(a["Q5"]) == 1 and a["Q5"][0]["room"].startswith("R5") and a["Q5"][0]["clicks"] == 3),
    ("Spare: 2F, shared with TACC", lambda a: a["Spare"]["floor"] == "2F" and a["Spare"]["others_on_floor"] == ["Taiwan Academic Cybersecurity Center (臺灣資安科技研究中心)"]),
]


def main():
    md = ["# Example queries over the KG", "",
          "Generated by `kg/queries.py` from `kg/kg.graphml`. Each query states which part of the ontology it uses.", ""]

    def section(title, uses, result_lines):
        md.extend([f"## {title}", "", f"*Uses:* {uses}", "", "```"] + [str(x) for x in result_lines] + ["```", ""])
        print(f"\n### {title}")
        for x in result_lines:
            print("  ", x)

    r = q_all_professors()
    section("1. All professors (class hierarchy)",
            "`instances('Professor')` returns members of every subclass: FullProfessor, DistinguishedProfessor "
            "(⊑ FullProfessor), AssociateProfessor, AssistantProfessor (rule R7).",
            [f"{k}: {len(v)} -> {', '.join(v)}" for k, v in r.items()] + [f"TOTAL Professor: {sum(len(v) for v in r.values())}"])
    r = q_web_tags()
    section("2. All VR tags, and the tags of type Web",
            "VRTag hierarchy (6 subclasses) + `tagIn` (inverse of `hasTag`, rule R2).",
            [f"{k}: {v}" for k, v in r.items()])
    section("3. Research centers inside the IA Building, with their floor",
            "class ResearchCenter + `locatedIn` IA_Building, which is inferred by R4 "
            "(locatedIn floor + floor containedInPlace building).", q_research_centers_in_building())
    section("4. Every room, facility or place inside the IA Building (any depth)",
            "transitive `containedInPlace` (rule R1); floors left out.", q_everything_in_building())
    section("5. Multi-hop: NTUST units running a TACC project, and their TWISC@NTUST members",
            "TACC ←fundedBy– Project –conductedBy→ Unit –subOrganizationOf→ NTUST; Unit ←memberOf– Person –memberOf→ TWISC@NTUST (4 hops).",
            [f"{u} | project: {p} | {len(m)} TWISC@NTUST members: {', '.join(m)}" for u, p, m in q_tacc_projects_by_ntust()])
    section("6. Multi-hop: what each VR room talks about or shows",
            "VRPanorama –hasTag→ VRTag –talksAbout→ (Organization | Document | Topic | Place | Event), plus `depicts`.",
            q_tags_about_cybersecurity_entities())

    a = answers()
    md.extend(["# Evaluation questions Q1-Q5: answers computed from the KG", ""])
    print("\n" + "=" * 78 + "\nQ1-Q5 computed from the KG\n" + "=" * 78)
    for k, v in a.items():
        md.extend([f"**{k}**", "", "```", str(v), "```", ""])
        print(f"{k}: {v}")
    md.extend(["## Checks against the expected values in the task", "", "| Check | Result |", "|---|---|"])
    print("\nChecks:")
    ok_all = True
    for desc, fn in EXPECTED:
        ok = bool(fn(a))
        ok_all &= ok
        md.append(f"| {desc} | {'PASS' if ok else 'FAIL'} |")
        print(f"  [{'PASS' if ok else 'FAIL'}] {desc}")
    (ROOT / "kg" / "queries.md").write_text("\n".join(md) + "\n")
    print("\nWrote kg/queries.md")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
