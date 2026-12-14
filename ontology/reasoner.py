"""
reasoner.py - a small forward-chaining reasoner over the ontology in ontology.json.

A fact (triple) is a dict:
    {"s": subject_id, "p": property, "o": object_id_or_literal, "source": file name(s), "method": ...}
method is "extraction" (read from a source), "rule" (hand-written mapping rule in the builder)
or "inferred" (created here). Inferred facts also get "rule" (R1..R7) and keep the sources of
their premises, so every derived fact can be traced back to data files.

Types are a separate dict: entity_id -> set of asserted classes.

Used by kg/build_kg.py. Running this file directly shows one worked example per rule
on a small excerpt of real facts, tests the constraints, and cross-checks the result with owlrl.

Run:  .venv/bin/python ontology/reasoner.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# ontology helpers
# ---------------------------------------------------------------------------
def load_ontology(path=HERE / "ontology.json"):
    return json.loads(Path(path).read_text())


def ancestors(onto, cls):
    """cls and all its super-classes, e.g. DistinguishedProfessor -> {..., Professor, Person, Thing}."""
    out = {cls}
    while cls in onto["classes"]:
        cls = onto["classes"][cls]["parent"]
        out.add(cls)
    return out


def closed_types(onto, types):
    """Rule R7 (subclass): add every super-class to each entity's type set."""
    return {e: set().union(*(ancestors(onto, c) for c in cs)) if cs else {"Thing"}
            for e, cs in types.items()}


def super_properties(onto, p):
    """Direct and indirect super-properties of p (excluding p)."""
    out, props = [], onto["object_properties"]
    while p in props and "sub" in props[p]:
        p = props[p]["sub"]
        out.append(p)
    return out


def is_object_property(onto, p):
    return p in onto["object_properties"]


# ---------------------------------------------------------------------------
# inference (R1-R6); R7 is closed_types()
# ---------------------------------------------------------------------------
def _join(*facts):
    """Merge the sources of the premises, e.g. 'a.txt+b.csv'."""
    parts = set()
    for f in facts:
        parts.update(f["source"].split("+"))
    return "+".join(sorted(parts))


def infer(onto, facts):
    """Apply R1-R6 until nothing new appears. Returns only the NEW facts."""
    props = onto["object_properties"]
    rules = {r["id"]: r for r in onto["rules"]}
    transitive = set(rules["R1"]["props"])
    symmetric = set(rules["R6"]["props"])
    inverse = {a: b for a, b in rules["R2"]["pairs"]}
    inverse.update({b: a for a, b in rules["R2"]["pairs"]})
    chains = [rules[k] for k in ("R3", "R3b", "R4")]

    known = {(f["s"], f["p"], f["o"]): f for f in facts if is_object_property(onto, f["p"])}
    new = []

    def add(s, p, o, rule, *premises):
        if (s, p, o) in known or s == o and p not in ("leadsTo",):
            return False
        f = {"s": s, "p": p, "o": o, "source": _join(*premises), "method": "inferred", "rule": rule,
             "because": " & ".join(f'{x["s"]} {x["p"]} {x["o"]}' for x in premises)}
        known[(s, p, o)] = f
        new.append(f)
        return True

    changed = True
    while changed:
        changed = False
        for f in list(known.values()):
            s, p, o = f["s"], f["p"], f["o"]
            for q in super_properties(onto, p):                     # R5 sub-property
                changed |= add(s, q, o, "R5", f)
            if p in inverse:                                         # R2 inverse
                changed |= add(o, inverse[p], s, "R2", f)
            if p in symmetric:                                       # R6 symmetric
                changed |= add(o, p, s, "R6", f)
        by_pred = {}
        for f in known.values():
            by_pred.setdefault(f["p"], []).append(f)
        for p in sorted(transitive):                                 # R1 transitive (sorted: same output every run)
            for f1 in by_pred.get(p, []):
                for f2 in by_pred.get(p, []):
                    if f1["o"] == f2["s"]:
                        changed |= add(f1["s"], p, f2["o"], "R1", f1, f2)
        for r in chains:                                             # R3, R4 property chains
            p1, p2 = r["chain"]
            for f1 in by_pred.get(p1, []):
                for f2 in by_pred.get(p2, []):
                    if f1["o"] == f2["s"]:
                        changed |= add(f1["s"], r["result"], f2["o"], r["id"][:2], f1, f2)
    return new


# ---------------------------------------------------------------------------
# constraints (C1-C4)
# ---------------------------------------------------------------------------
def check_triple(onto, types_closed, s, p, o):
    """C3 domain/range check for ONE triple. Returns None if fine, else a reason string."""
    if not is_object_property(onto, p):
        dom = onto["data_properties"].get(p, {}).get("domain")
        if dom is None:
            return f"unknown property '{p}'"
        if "Thing" not in dom and not types_closed.get(s, {"Thing"}) & set(dom):
            return f"domain: {s} {sorted(types_closed.get(s, []))} is not one of {dom}"
        return None
    d = onto["object_properties"][p]
    ts, to = types_closed.get(s, {"Thing"}), types_closed.get(o, {"Thing"})
    if "Thing" not in d["domain"] and not ts & set(d["domain"]):
        return f"domain: {s} {sorted(ts - {'Thing'})} is not one of {d['domain']}"
    if "Thing" not in d["range"] and not to & set(d["range"]):
        return f"range: {o} {sorted(to - {'Thing'})} is not one of {d['range']}"
    return None


def check_constraints(onto, facts, types):
    """Return a list of (constraint_id, message) for the whole graph."""
    out = []
    tc = closed_types(onto, types)
    disjoint = onto["disjoint"]
    for e, cs in tc.items():                                         # C1 disjoint
        top = [c for c in disjoint if c in cs]
        if len(top) > 1:
            out.append(("C1", f"{e} is typed {top}, but these classes are disjoint"))
    tag_rooms = {e: set() for e, cs in tc.items() if "VRTag" in cs}  # C2 cardinality
    for f in facts:
        if f["p"] == "hasTag":
            tag_rooms.setdefault(f["o"], set()).add(f["s"])
        if f["p"] == "tagIn":
            tag_rooms.setdefault(f["s"], set()).add(f["o"])
    for t, rooms in tag_rooms.items():
        if len(rooms) != 1:
            out.append(("C2", f"{t} is in {len(rooms)} panoramas {sorted(rooms)}; expected exactly 1"))
    for f in facts:                                                  # C3 domain/range
        why = check_triple(onto, tc, f["s"], f["p"], f["o"])
        if why:
            out.append(("C3", f"({f['s']} {f['p']} {f['o']}) rejected - {why}"))
    for f in facts:                                                  # C4 tag type
        if f["p"] == "tagType":
            want = f["o"] + "Tag"
            if want not in tc.get(f["s"], set()):
                out.append(("C4", f"{f['s']} has tagType '{f['o']}' but is typed {sorted(types.get(f['s'], []))}"))
    return out


# ---------------------------------------------------------------------------
# worked examples on a small excerpt of real facts (the full KG is built in PHASE 2)
# ---------------------------------------------------------------------------
M, F, T, P = ("twisc_ntust_members.txt", "floor_plan.csv", "tour.txt", "twisc_home.txt")
EXAMPLE_TYPES = {
    "P01": {"FullProfessor"},            # 查士朝, Professor
    "P02": {"DistinguishedProfessor"},   # 賴源正, Distinguished Professor
    "DeptIM": {"Department"}, "NTUST": {"University"},
    "TWISC_NTUST": {"ResearchCenter"}, "TWISC": {"ResearchCenter"},
    "IA_Building": {"Building"}, "IA_2F": {"Floor"}, "IA_10F": {"Floor"},
    "IA_10F_TeachersOffice": {"Room"},
    "R5": {"VRPanorama"}, "T5": {"PDFTag"},
}
LABELS = {"P01": "查士朝", "P02": "賴源正", "DeptIM": "Dept. of Information Management",
          "TWISC_NTUST": "TWISC@NTUST", "TWISC": "TWISC (national center)",
          "IA_10F_TeachersOffice": "Teachers' Research Office (10F)", "R5": "R5 meeting room", "T5": "T5 PDF tag"}


def fact(s, p, o, src, method="extraction"):
    return {"s": s, "p": p, "o": o, "source": src, "method": method}


EXAMPLE_FACTS = [
    fact("P01", "directs", "TWISC_NTUST", M),
    fact("P01", "memberOf", "DeptIM", M),
    fact("P02", "memberOf", "DeptIM", M),
    fact("DeptIM", "subOrganizationOf", "NTUST", M),
    fact("TWISC_NTUST", "locatedIn", "IA_2F", F),
    fact("IA_2F", "containedInPlace", "IA_Building", F, "rule"),
    fact("IA_10F", "containedInPlace", "IA_Building", F, "rule"),
    fact("IA_10F_TeachersOffice", "containedInPlace", "IA_10F", F),
    fact("TWISC_NTUST", "partnerCenterOf", "TWISC", P),
    fact("R5", "hasTag", "T5", T),
    fact("T5", "tagType", "PDF", T),
]

# deliberately WRONG facts, used only to show that the constraints catch errors
BAD_FACTS = [
    fact("TWISC_NTUST", "memberOf", "NTUST", "TEST"),       # C3: memberOf needs a Person as subject
    fact("R4", "hasTag", "T5", "TEST"),                      # C2: T5 would be in two panoramas
    fact("T5", "tagType", "Web", "TEST"),                    # C4: a PDFTag claiming to be a Web tag
]
BAD_TYPES = {"TWISC": {"ResearchCenter", "Person"}, "R4": {"VRPanorama"}}   # C1: TWISC typed as a Person by mistake


def owlrl_crosscheck(onto, facts, expected):
    """Load ontology.ttl + the example facts into rdflib, run the OWL 2 RL closure (owlrl),
    and report which of our inferred facts the standard reasoner also derives."""
    import owlrl
    from rdflib import Graph, Literal, Namespace, RDF
    ns = Namespace(onto["namespace"])
    g = Graph().parse(HERE / "ontology.ttl")
    for e, cs in EXAMPLE_TYPES.items():
        for c in cs:
            g.add((ns[e], RDF.type, ns[c]))
    for f in facts:
        o = ns[f["o"]] if is_object_property(onto, f["p"]) else Literal(f["o"])
        g.add((ns[f["s"]], ns[f["p"]], o))
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    hits = [(s, p, o) for s, p, o in expected if (ns[s], ns[p], ns[o]) in g]
    miss = [x for x in expected if x not in hits]
    extra_types = [c for c in ("FullProfessor", "Professor", "Person") if (ns["P02"], RDF.type, ns[c]) in g]
    return hits, miss, extra_types


def demo():
    onto = load_ontology()
    lab = lambda x: f"{x} ({LABELS[x]})" if x in LABELS else x
    print("=" * 78)
    print("WORKED EXAMPLES - input: 11 extracted facts from the data files")
    print("=" * 78)
    bad = [(f, check_triple(onto, closed_types(onto, EXAMPLE_TYPES), f["s"], f["p"], f["o"])) for f in EXAMPLE_FACTS]
    assert not any(w for _, w in bad), bad
    new = infer(onto, EXAMPLE_FACTS)
    by_rule = {}
    for f in new:
        by_rule.setdefault(f["rule"], []).append(f)
    names = {r["id"]: r["text"] for r in onto["rules"]}
    for rid in sorted(by_rule):
        print(f"\n{rid}: {names[rid]}")
        for f in by_rule[rid]:
            print(f"   NEW  {lab(f['s'])} --{f['p']}--> {lab(f['o'])}")
            print(f"        because {f['because']}   [source: {f['source']}]")
    print("\nR7: subclass inference (types)")
    tc = closed_types(onto, EXAMPLE_TYPES)
    print(f"   NEW  P02 (賴源正) is a {sorted(tc['P02'] - {'DistinguishedProfessor', 'Thing'})}"
          f"   because DistinguishedProfessor ⊑ FullProfessor ⊑ Professor ⊑ Person")
    print(f"\n=> {len(new)} new facts inferred from {len(EXAMPLE_FACTS)} input facts")

    print("\n" + "=" * 78)
    print("CONSTRAINT TESTS - deliberately wrong facts (source = TEST), must be caught")
    print("=" * 78)
    types = {**EXAMPLE_TYPES, **BAD_TYPES}
    for cid, msg in check_constraints(onto, EXAMPLE_FACTS + BAD_FACTS, types):
        print(f"   {cid}: {msg}")
    clean = check_constraints(onto, EXAMPLE_FACTS + new, EXAMPLE_TYPES)
    print(f"   (the 11 real facts + inferred facts: {len(clean)} violations)")

    print("\n" + "=" * 78)
    print("CROSS-CHECK with owlrl (standard OWL 2 RL reasoner over ontology.ttl)")
    print("=" * 78)
    expected = [(f["s"], f["p"], f["o"]) for f in new]
    hits, miss, extra_types = owlrl_crosscheck(onto, EXAMPLE_FACTS, expected)
    print(f"   owlrl also derives {len(hits)}/{len(expected)} of our inferred facts")
    for m in miss:
        print(f"   NOT derived by owlrl: {m}")
    print(f"   owlrl types for P02: {extra_types}")
    return new


if __name__ == "__main__":
    demo()
