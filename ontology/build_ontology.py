"""
build_ontology.py - the ontology (T-Box) of the IA Building Cybersecurity KG.

This file is the single place where classes, properties and rules are defined.
Running it writes:
  ontology/ontology.json  - read by the KG pipeline (kg/build_kg.py) and the reasoner
  ontology/ontology.ttl   - the same ontology as OWL/RDF (Turtle), written with rdflib
The reasons behind every design choice are in ontology/ontology.md.

Run:  .venv/bin/python ontology/build_ontology.py
"""
import json
from pathlib import Path

from rdflib import Graph, Namespace, Literal, URIRef, BNode
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, OWL, XSD, SKOS

HERE = Path(__file__).resolve().parent
BASE = "http://example.org/iakg#"          # our own namespace (example.org = no real owner)
IAKG = Namespace(BASE)
SCHEMA = Namespace("https://schema.org/")
WD = Namespace("http://www.wikidata.org/prop/direct/")

# ---------------------------------------------------------------------------
# 1. CLASSES: name -> (parent, alignment, comment)
#    alignment = (kind, target) with kind in
#      "equivalent"  our class means the same as the schema.org class
#      "subClassOf"  our class is narrower than the schema.org class
#      "closeMatch"  similar meaning, but schema.org models it differently
#      None          new class, no good match
# ---------------------------------------------------------------------------
CLASSES = {
    # --- agents -----------------------------------------------------------
    "Organization":       ("Thing", ("equivalent", "schema:Organization"), "Any organized group: university, department, center, office, company, agency."),
    "University":         ("Organization", ("equivalent", "schema:CollegeOrUniversity"), "A degree-granting university, e.g. NTUST."),
    "Department":         ("Organization", ("subClassOf", "schema:Organization"), "An academic department inside a university."),
    "ResearchCenter":     ("Organization", ("subClassOf", "schema:ResearchOrganization"), "A center whose own name or page says it does research (e.g. TWISC@NTUST, TACC)."),
    "AdministrativeUnit": ("Organization", ("subClassOf", "schema:Organization"), "An office or service unit (incubator, technology transfer, IT center)."),
    "Committee":          ("Organization", ("subClassOf", "schema:Organization"), "A decision body, e.g. the Information Security Committee."),
    "GovernmentAgency":   ("Organization", ("equivalent", "schema:GovernmentOrganization"), "A government body, e.g. NSTC."),
    "Company":            ("Organization", ("equivalent", "schema:Corporation"), "A private company, e.g. Onyx Healthcare Inc."),
    "Association":        ("Organization", ("subClassOf", "schema:Organization"), "A membership association, e.g. the alumni association."),
    "Person":             ("Thing", ("equivalent", "schema:Person"), "A named human being."),
    "Professor":          ("Person", None, "A person with a professor title (schema.org only has jobTitle text)."),
    "FullProfessor":      ("Professor", None, "Title 'Professor'."),
    "DistinguishedProfessor": ("FullProfessor", None, "Title 'Distinguished Professor' (a full professor with an honorary rank)."),
    "AssociateProfessor": ("Professor", None, "Title 'Associate Professor'."),
    "AssistantProfessor": ("Professor", None, "Title 'Assistant Professor'."),
    "Researcher":         ("Person", None, "A person with a researcher position but no professor title."),
    "Role":               ("Thing", ("closeMatch", "schema:OrganizationRole"), "A position named without a person, e.g. 'President of NTUST'."),
    # --- places -----------------------------------------------------------
    "Place":              ("Thing", ("equivalent", "schema:Place"), "A physical location."),
    "Building":           ("Place", ("subClassOf", "schema:Place"), "A building, e.g. the IA Building."),
    "Floor":              ("Place", None, "One floor of a building (schema.org only has the floorLevel property)."),
    "Room":               ("Place", ("closeMatch", "schema:Room"), "A room or set of rooms, e.g. Teachers' Research Office, Room MA305, the lab."),
    "Facility":           ("Place", ("subClassOf", "schema:Place"), "A shared facility: cafeteria, coffee shop, sports court."),
    # --- VR tour ----------------------------------------------------------
    "VRTour":             ("Thing", ("subClassOf", "schema:CreativeWork"), "A published iStaging VR tour."),
    "VRPanorama":         ("Thing", ("subClassOf", "schema:ImageObject"), "One 360-degree panorama (= one room/scene) of a VR tour."),
    "VRTag":              ("Thing", None, "An information tag placed inside a panorama."),
    "SingleTag":          ("VRTag", None, "iStaging tag type 'Single' (one text card)."),
    "MultiTag":           ("VRTag", None, "iStaging tag type 'Multi' (several items in one tag)."),
    "VideoTag":           ("VRTag", None, "iStaging tag type 'Video'."),
    "ImageTag":           ("VRTag", None, "iStaging tag type 'Image'."),
    "WebTag":             ("VRTag", None, "iStaging tag type 'Web' (embedded web page)."),
    "PDFTag":             ("VRTag", None, "iStaging tag type 'PDF'."),
    # --- documents ----------------------------------------------------------
    "Document":           ("Thing", ("subClassOf", "schema:CreativeWork"), "A written or published work."),
    "Policy":             ("Document", ("subClassOf", "schema:CreativeWork"), "An official policy, e.g. the NTUST Information Security Policy."),
    "PolicyRule":         ("Document", None, "One numbered rule inside a Policy."),
    "Webpage":            ("Document", ("equivalent", "schema:WebPage"), "A web page (our source summaries come from web pages)."),
    "Law":                ("Document", ("equivalent", "schema:Legislation"), "A law, e.g. the Personal Data Protection Act."),
    "Signage":            ("Document", None, "A physical sign, e.g. the IA Building floor directory."),
    # --- programs, projects, topics, events ----------------------------------
    "Program":            ("Thing", None, "A long-running scheme (education or funding), not an organization."),
    "AcademicProgram":    ("Program", ("equivalent", "schema:EducationalOccupationalProgram"), "A degree or certificate program, e.g. master's program."),
    "FundingProgram":     ("Program", ("closeMatch", "schema:FundingScheme"), "A government funding or development program."),
    "Project":            ("Thing", ("equivalent", "schema:Project"), "A concrete research or development project."),
    "Topic":              ("Thing", ("subClassOf", "schema:DefinedTerm"), "A subject, e.g. zero trust, backups, Cloudflare outage."),
    "Event":              ("Thing", ("equivalent", "schema:Event"), "Something that happens at a time."),
    "Meeting":            ("Event", None, "A (recurring) meeting, e.g. the weekly lab meeting."),
    "AcademicEvent":      ("Event", None, "A workshop, forum or conference."),
}

# Top-level classes that can never share an instance (constraint C1).
DISJOINT = ["Person", "Organization", "Role", "Place", "VRTour", "VRPanorama",
            "VRTag", "Document", "Program", "Project", "Topic", "Event"]

# ---------------------------------------------------------------------------
# 2. OBJECT PROPERTIES
#    domain / range are lists (a list of >1 class means "one of these").
#    chars: transitive, symmetric, functional;  inverse: name of the inverse;
#    sub: super-property;  derived: only produced by rules, never extracted.
# ---------------------------------------------------------------------------
OBJ = {
    # people and organizations
    "memberOf":        dict(domain=["Person"], range=["Organization"], inverse="hasMember", align=("subPropertyOf", "schema:memberOf"), comment="Person belongs to an organization."),
    "hasMember":       dict(domain=["Organization"], range=["Person"], inverse="memberOf", align=("equivalent", "schema:member"), comment="Inverse of memberOf."),
    "directs":         dict(domain=["Person"], range=["ResearchCenter"], sub="memberOf", comment="Person is the director of a research center (a director is also a member)."),
    "affiliatedWith":  dict(domain=["Person"], range=["Organization"], derived=True, align=("equivalent", "schema:affiliation"), comment="Derived by rule R3 only."),
    "subOrganizationOf": dict(domain=["Organization"], range=["Organization"], chars=["transitive"], sub="partOf", align=("equivalent", "schema:parentOrganization"), comment="Organization is a unit of a larger organization."),
    "memberInstitutionOf": dict(domain=["Organization"], range=["Organization"], align=("subPropertyOf", "schema:memberOf"), comment="Institution is a member of a consortium or program center (e.g. NTUST in TACC)."),
    "partnerOf":       dict(domain=["Organization"], range=["Organization"], chars=["symmetric"], comment="Two organizations work together."),
    "partnerCenterOf": dict(domain=["ResearchCenter"], range=["ResearchCenter"], sub="partnerOf", comment="A university center belongs to a national center's partner network (TWISC@NTUST -> TWISC)."),
    "establishedBy":   dict(domain=["Organization"], range=["Organization"], align=("equivalent", "schema:founder"), comment="Who launched/founded the organization."),
    "fundedBy":        dict(domain=["Organization", "Project", "Program"], range=["Organization", "Program"], align=("equivalent", "schema:funder"), comment="Who or which program pays for it."),
    "offersProgram":   dict(domain=["Organization"], range=["AcademicProgram"], align=("closeMatch", "schema:provider (inverse)"), comment="Department offers a degree/certificate program."),
    "linkedProgram":   dict(domain=["Organization"], range=["FundingProgram"], comment="Organization is linked to a national program (as stated on its page)."),
    "conductedBy":     dict(domain=["Project"], range=["Organization"], comment="Which organization runs the project."),
    "hasWebsite":      dict(domain=["Organization"], range=["Webpage"], align=("closeMatch", "schema:url"), comment="Official web page of the organization."),
    "roleIn":          dict(domain=["Role"], range=["Organization"], comment="The organization a role belongs to (President -> NTUST)."),
    # places
    "partOf":          dict(domain=["Thing"], range=["Thing"], chars=["transitive"], align=("closeMatch", "schema:isPartOf"), comment="Generic part-whole; parent of the more specific part-of properties."),
    "containedInPlace": dict(domain=["Place"], range=["Place"], chars=["transitive"], sub="partOf", align=("equivalent", "schema:containedInPlace"), comment="Room in Floor, Floor in Building."),
    "locatedIn":       dict(domain=["Organization", "Event"], range=["Place"], align=("equivalent", "schema:location"), comment="Where an organization or event is."),
    "nextTo":          dict(domain=["Place"], range=["Place"], chars=["symmetric"], comment="Two places are next to each other."),
    # documents, policy
    "ruleOf":          dict(domain=["PolicyRule"], range=["Policy"], sub="partOf", align=("subPropertyOf", "schema:isPartOf"), comment="A numbered rule belongs to a policy."),
    "governs":         dict(domain=["Policy"], range=["Organization"], align=("closeMatch", "schema:legislationJurisdiction"), comment="The organization the policy applies to."),
    "responsibleFor":  dict(domain=["Organization"], range=["PolicyRule"], comment="The unit that carries out a policy rule."),
    "reviews":         dict(domain=["Organization"], range=["Policy"], comment="The body that reviews the policy."),
    "approves":        dict(domain=["Role", "Person"], range=["Policy"], comment="Who approves the policy."),
    "compliesWith":    dict(domain=["Policy", "PolicyRule"], range=["Law"], comment="Policy rule requires compliance with a law."),
    "hasTopic":        dict(domain=["Project", "Event", "Document", "Organization"], range=["Topic"], align=("subPropertyOf", "schema:about"), comment="Main subject."),
    "broader":         dict(domain=["Topic"], range=["Topic"], align=("equivalent", "skos:broader"), comment="Topic hierarchy (Cloudflare outage -> cybersecurity)."),
    "mentions":        dict(domain=["Document"], range=["Thing"], align=("equivalent", "schema:mentions"), comment="A document/sign names this entity."),
    # VR tour
    "panoramaInTour":  dict(domain=["VRPanorama"], range=["VRTour"], sub="partOf", align=("subPropertyOf", "schema:isPartOf"), comment="Panorama belongs to a tour."),
    "leadsTo":         dict(domain=["VRPanorama"], range=["VRPanorama"], comment="A hotspot: clicking it in the source panorama opens the target. Directed, NOT symmetric."),
    "hasTag":          dict(domain=["VRPanorama"], range=["VRTag"], inverse="tagIn", comment="Panorama contains this tag."),
    "tagIn":           dict(domain=["VRTag"], range=["VRPanorama"], inverse="hasTag", chars=["functional"], comment="Inverse of hasTag; exactly one per tag (C2)."),
    "talksAbout":      dict(domain=["VRTag"], range=["Organization", "Document", "Topic", "Place", "Event"], align=("subPropertyOf", "schema:about"), comment="What the tag content is about."),
    "depicts":         dict(domain=["VRPanorama"], range=["Thing"], align=("equivalent", "wd:P180"), comment="Something visible in the panorama itself (not in a tag), e.g. the TWISC plaque."),
    "panoramaOf":      dict(domain=["VRPanorama"], range=["Place"], align=("equivalent", "schema:contentLocation"), comment="The place the panorama was taken in."),
}

# ---------------------------------------------------------------------------
# 3. DATA PROPERTIES: name -> (domain list, xsd type, alignment, comment)
# ---------------------------------------------------------------------------
DATA = {
    "name":        (["Thing"], "string", "schema:name", "English name (or the Chinese name when no English name exists)."),
    "nameZh":      (["Thing"], "string", "schema:alternateName", "Chinese name, kept as a label next to the English name."),
    "personId":    (["Person"], "string", "schema:identifier", "Our ID (P01...). Persons have no English name in the sources."),
    "title":       (["Person"], "string", "schema:jobTitle", "Title as written in the source, e.g. 'Associate Professor'."),
    "foundedYear": (["Organization"], "gYear", "schema:foundingDate", "Year of founding / launch."),
    "phone":       (["Organization"], "string", "schema:telephone", "Phone number as written."),
    "address":     (["Organization", "Place"], "string", "schema:address", "Postal address as written."),
    "url":         (["Thing"], "anyURI", "schema:url", "Web address."),
    "floorNumber": (["Floor"], "string", None, "Label on the sign: '11F', '2F', 'B1'."),
    "floorLevel":  (["Floor"], "integer", "schema:floorLevel", "Number for sorting: B1 = -1, 1F = 1."),
    "tagType":     (["VRTag"], "string", None, "One of: Single, Multi, Video, Web, Image, PDF (must match the tag subclass)."),
    "description": (["Thing"], "string", "schema:description", "Short free text from the source."),
    "startDate":   (["Event", "Program", "Organization"], "date", "schema:startDate", "Start date."),
    "endDate":     (["Event", "Program", "Organization"], "date", "schema:endDate", "End date."),
    "dateAdopted": (["Policy"], "date", "schema:dateCreated", "Date first adopted."),
    "dateRevised": (["Policy"], "date", "schema:dateModified", "Date of a revision (can repeat)."),
    "ruleNumber":  (["PolicyRule"], "integer", "schema:position", "Number of the rule inside its policy."),
    "pageCount":   (["Document"], "integer", "schema:numberOfPages", "Number of pages."),
    "recurrence":  (["Event"], "string", "schema:eventSchedule", "e.g. 'weekly, Wednesday'."),
    "locationText": (["Event"], "string", None, "Location as free text when no Place entity exists."),
    "verified":    (["Thing"], "boolean", None, "True if the item was checked by hand in the published tour."),
}
TAG_TYPES = ["Single", "Multi", "Video", "Web", "Image", "PDF"]

# ---------------------------------------------------------------------------
# 4. RULES (implemented in ontology/reasoner.py; also written as OWL axioms in the .ttl)
# ---------------------------------------------------------------------------
RULES = [
    dict(id="R1", kind="transitive", props=["partOf", "containedInPlace", "subOrganizationOf"],
         text="partOf and its sub-properties are transitive: (a p b) and (b p c) => (a p c)."),
    dict(id="R2", kind="inverse", pairs=[["memberOf", "hasMember"], ["hasTag", "tagIn"]],
         text="(a memberOf b) <=> (b hasMember a); (r hasTag t) <=> (t tagIn r)."),
    dict(id="R3", kind="chain", chain=["memberOf", "subOrganizationOf"], result="affiliatedWith",
         text="(p memberOf d) and (d subOrganizationOf u) => (p affiliatedWith u). Also (p affiliatedWith d) and (d subOrganizationOf u) => (p affiliatedWith u)."),
    dict(id="R3b", kind="chain", chain=["affiliatedWith", "subOrganizationOf"], result="affiliatedWith",
         text="Lets R3 climb more than one level of sub-organizations."),
    dict(id="R4", kind="chain", chain=["locatedIn", "containedInPlace"], result="locatedIn",
         text="(o locatedIn f) and (f containedInPlace b) => (o locatedIn b)."),
    dict(id="R5", kind="subproperty",
         text="(a p b) and p subPropertyOf q => (a q b); e.g. directs => memberOf, containedInPlace => partOf."),
    dict(id="R6", kind="symmetric", props=["partnerOf", "nextTo"],
         text="(a p b) => (b p a)."),
    dict(id="R7", kind="subclass",
         text="(x type C) and C subClassOf D => (x type D); e.g. DistinguishedProfessor => FullProfessor => Professor => Person."),
    dict(id="C1", kind="disjoint", classes=DISJOINT,
         text="Top-level classes are pairwise disjoint, e.g. nothing is both a Person and an Organization."),
    dict(id="C2", kind="cardinality", cls="VRTag", prop="tagIn", exactly=1,
         text="Every VRTag is in exactly one VRPanorama."),
    dict(id="C3", kind="domain_range",
         text="Closed-world check used by the KG builder: a triple whose subject/object type does not fit the property's domain/range is rejected and logged."),
    dict(id="C4", kind="tag_type",
         text="A tag's tagType value must match its subclass (Web -> WebTag, ...)."),
]


def class_parents():
    return {c: p for c, (p, _, _) in CLASSES.items()}


def to_json(path):
    """ontology.json: the format used by the Python pipeline."""
    data = {
        "namespace": BASE,
        "classes": {c: {"parent": p, "alignment": a, "comment": t} for c, (p, a, t) in CLASSES.items()},
        "disjoint": DISJOINT,
        "object_properties": OBJ,
        "data_properties": {k: {"domain": d, "type": t, "alignment": a, "comment": c} for k, (d, t, a, c) in DATA.items()},
        "tag_types": TAG_TYPES,
        "rules": RULES,
    }
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def curie(text):
    """'schema:Person' -> URIRef."""
    prefix, local = text.split(":", 1)
    return {"schema": SCHEMA, "skos": SKOS, "wd": WD}[prefix][local]


_BN = [0]


def bnode():
    """A blank node with a fixed id (b1, b2, ...), so ontology.ttl is the same on every run."""
    _BN[0] += 1
    return BNode(f"b{_BN[0]}")


def class_or_union(g, names):
    """One class -> its URI; several classes -> an owl:unionOf blank node."""
    uris = [OWL.Thing if n == "Thing" else IAKG[n] for n in names]
    if len(uris) == 1:
        return uris[0]
    node, lst = bnode(), bnode()
    Collection(g, lst, uris)
    g.add((node, RDF.type, OWL.Class))
    g.add((node, OWL.unionOf, lst))
    return node


def to_turtle(path):
    g = Graph()
    for p, ns in [("iakg", IAKG), ("schema", SCHEMA), ("owl", OWL), ("skos", SKOS), ("wdt", WD)]:
        g.bind(p, ns)
    onto = URIRef(BASE.rstrip("#"))
    g.add((onto, RDF.type, OWL.Ontology))
    g.add((onto, RDFS.label, Literal("IA Building Cybersecurity Ontology")))
    g.add((onto, RDFS.comment, Literal("Ontology for the IA Building (NTUST), its cybersecurity units, people, policy and VR tour. See ontology.md.")))

    # classes + is-a + alignment
    for c, (parent, align, comment) in CLASSES.items():
        u = IAKG[c]
        g.add((u, RDF.type, OWL.Class))
        g.add((u, RDFS.label, Literal(c)))
        g.add((u, RDFS.comment, Literal(comment)))
        g.add((u, RDFS.subClassOf, OWL.Thing if parent == "Thing" else IAKG[parent]))
        if align:
            kind, target = align
            pred = {"equivalent": OWL.equivalentClass, "subClassOf": RDFS.subClassOf,
                    "closeMatch": SKOS.closeMatch}[kind]
            g.add((u, pred, curie(target)))

    # disjoint top-level classes (C1)
    node, lst = bnode(), bnode()
    Collection(g, lst, [IAKG[c] for c in DISJOINT])
    g.add((node, RDF.type, OWL.AllDisjointClasses))
    g.add((node, OWL.members, lst))

    # object properties
    for p, d in OBJ.items():
        u = IAKG[p]
        g.add((u, RDF.type, OWL.ObjectProperty))
        g.add((u, RDFS.label, Literal(p)))
        g.add((u, RDFS.comment, Literal(d["comment"])))
        g.add((u, RDFS.domain, class_or_union(g, d["domain"])))
        g.add((u, RDFS.range, class_or_union(g, d["range"])))
        for ch in d.get("chars", []):
            g.add((u, RDF.type, {"transitive": OWL.TransitiveProperty, "symmetric": OWL.SymmetricProperty,
                                 "functional": OWL.FunctionalProperty}[ch]))
        if "inverse" in d:
            g.add((u, OWL.inverseOf, IAKG[d["inverse"]]))
        if "sub" in d:
            g.add((u, RDFS.subPropertyOf, IAKG[d["sub"]]))
        if "align" in d:
            kind, target = d["align"]
            if "(" in target:            # free-text note, not a real term
                g.add((u, SKOS.note, Literal("close to " + target)))
                continue
            pred = {"equivalent": OWL.equivalentProperty, "subPropertyOf": RDFS.subPropertyOf,
                    "closeMatch": SKOS.closeMatch}[kind]
            g.add((u, pred, curie(target)))

    # property chains (R3, R3b, R4)
    for r in RULES:
        if r["kind"] == "chain":
            lst = bnode()
            Collection(g, lst, [IAKG[p] for p in r["chain"]])
            g.add((IAKG[r["result"]], OWL.propertyChainAxiom, lst))

    # data properties
    for p, (dom, typ, align, comment) in DATA.items():
        u = IAKG[p]
        g.add((u, RDF.type, OWL.DatatypeProperty))
        g.add((u, RDFS.label, Literal(p)))
        g.add((u, RDFS.comment, Literal(comment)))
        g.add((u, RDFS.domain, class_or_union(g, dom)))
        g.add((u, RDFS.range, XSD[typ]))
        if align:
            g.add((u, RDFS.subPropertyOf if p != "name" else OWL.equivalentProperty, curie(align)))

    # cardinality (C2): every VRTag tagIn exactly 1 VRPanorama
    r = bnode()
    g.add((r, RDF.type, OWL.Restriction))
    g.add((r, OWL.onProperty, IAKG.tagIn))
    g.add((r, OWL.cardinality, Literal(1, datatype=XSD.nonNegativeInteger)))
    g.add((IAKG.VRTag, RDFS.subClassOf, r))

    g.serialize(path, format="turtle")
    return g


def fill_md_tables(path):
    """Regenerate the class/property tables inside ontology.md, so the text never drifts from the code."""
    def depth(c):
        d = 0
        while c in CLASSES:
            c, d = CLASSES[c][0], d + 1
        return d

    def order(parent="Thing"):   # depth-first order of the class tree
        for c, (p, _, _) in CLASSES.items():
            if p == parent:
                yield c
                yield from order(c)

    rows = ["| Class | is-a | schema.org alignment | Meaning |", "|---|---|---|---|"]
    for c in order():
        p, a, t = CLASSES[c]
        rows.append(f"| {'&nbsp;' * 3 * (depth(c) - 1)}`{c}` | {p} | {f'{a[0]} {a[1]}' if a else 'new'} | {t} |")
    tables = {"CLASSES": rows}

    rows = ["| Property | Domain | Range | Char. | Inverse / sub of | Alignment | Meaning |", "|---|---|---|---|---|---|---|"]
    for p, d in OBJ.items():
        ch = ",".join(x[0].upper() for x in d.get("chars", []))
        rel = "; ".join(x for x in [f"inverse {d['inverse']}" if "inverse" in d else "",
                                    f"sub of {d['sub']}" if "sub" in d else ""] if x)
        al = f"{d['align'][0]} {d['align'][1]}" if "align" in d else "new"
        rows.append(f"| `{p}` | {' &#124; '.join(d['domain'])} | {' &#124; '.join(d['range'])} | {ch} | {rel} | {al} |"
                    f" {d['comment']}{' **(inferred only)**' if d.get('derived') else ''} |")
    tables["OBJECT"] = rows

    rows = ["| Property | Domain | Type (xsd) | Alignment | Meaning |", "|---|---|---|---|---|"]
    for p, (dom, typ, al, c) in DATA.items():
        rows.append(f"| `{p}` | {' &#124; '.join(dom)} | {typ} | {al or 'new'} | {c} |")
    tables["DATA"] = rows

    text = path.read_text()
    for key, rows in tables.items():
        start, end = f"<!-- AUTO:{key} -->", f"<!-- /AUTO:{key} -->"
        i, j = text.index(start) + len(start), text.index(end)
        text = text[:i] + "\n" + "\n".join(rows) + "\n" + text[j:]
    path.write_text(text)


def main():
    to_json(HERE / "ontology.json")
    if (HERE / "ontology.md").exists():
        fill_md_tables(HERE / "ontology.md")
    g = to_turtle(HERE / "ontology.ttl")
    n_cls = len(CLASSES)
    kinds = [a[0] if a else "new" for _, a, _ in CLASSES.values()]
    n_obj, n_data = len(OBJ), len(DATA)
    print(f"[ontology] classes: {n_cls} (schema.org alignment: {kinds.count('equivalent')} equivalent, "
          f"{kinds.count('subClassOf')} subClassOf, {kinds.count('closeMatch')} closeMatch, {kinds.count('new')} new)")
    print(f"[ontology] object properties: {n_obj} (transitive: {sum('transitive' in d.get('chars', []) for d in OBJ.values())}, "
          f"symmetric: {sum('symmetric' in d.get('chars', []) for d in OBJ.values())}, "
          f"inverse pairs: {sum('inverse' in d for d in OBJ.values()) // 2}, sub-properties: {sum('sub' in d for d in OBJ.values())})")
    print(f"[ontology] data properties: {n_data}")
    print(f"[ontology] rules: {sum(r['id'].startswith('R') for r in RULES)} inference rules + "
          f"{sum(r['id'].startswith('C') for r in RULES)} constraints")
    print(f"[ontology] wrote ontology.json and ontology.ttl ({len(g)} RDF triples)")


if __name__ == "__main__":
    main()
