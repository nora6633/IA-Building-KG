"""
build_kg.py - ontology-guided construction of the knowledge graph (PHASE 2).

Reads ONLY the files in data/. Every entity gets an ontology class; every triple gets
  source  = the data file it came from (or several, joined with '+', for inferred triples)
  method  = extraction (read from the text) | rule (hand-written mapping rule) | inferred (reasoner)
Triples that break the ontology's domain/range (constraint C3, checked with reasoner.check_triple)
are NOT added; they are written to kg/rejected_triples.log.

Outputs (kg/):
  kg.graphml           the graph (NetworkX MultiDiGraph) for other tools
  triples.csv          subject, predicate, object, source, method, rule, note
  nodes.csv            id, class, all classes (with super-classes), name, nameZh, aliases, data properties
  alias_table.csv      alias -> canonical entity (entity resolution)
  rejected_triples.log triples refused by the domain/range check
  gaps.log             things the sources do not say (so the KG does not say them either)

Run:  .venv/bin/python kg/build_kg.py
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
DATA, SRC, OUT = ROOT / "data", ROOT / "data" / "sources", ROOT / "kg"
sys.path.insert(0, str(ROOT / "ontology"))
import reasoner  # noqa: E402  (ontology/reasoner.py)

ONTO = reasoner.load_ontology()
MULTI_VALUED = {"dateRevised", "description"}   # all other data properties keep one value


# ===========================================================================
# 1. KG store with ontology checks and entity resolution
# ===========================================================================
def norm(text):
    """Key for alias matching: lower case, no spaces/punctuation (CJK kept)."""
    return re.sub(r"[\s\.\,\'\"\(\)\-&@:;/]+", "", text.lower())


def slug(text):
    return re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9]+", "_", text)).strip("_")


class KG:
    def __init__(self):
        self.types = {}                  # id -> set of asserted classes
        self.attrs = defaultdict(dict)   # id -> data properties
        self.facts = []                  # all accepted triples (object + data properties + types)
        self.rejected = []               # (triple, reason)
        self.gaps = []                   # (source, text)
        self.alias = {}                  # norm(alias) -> id
        self.alias_rows = []             # (alias, id, source)
        self.url_index = {}              # url -> id (entity resolution by URL)

    # --- entities -----------------------------------------------------------
    def resolve(self, mention):
        return self.alias.get(norm(mention))

    def add_alias(self, eid, alias, source):
        key = norm(alias)
        if not key:
            return
        if key in self.alias and self.alias[key] != eid:
            raise ValueError(f"alias clash: '{alias}' -> {self.alias[key]} and {eid}")
        if key not in self.alias:
            self.alias[key] = eid
        if (alias, eid, source) not in self.alias_rows:      # remember every file the name was seen in
            self.alias_rows.append((alias, eid, source))

    def link(self, mention, source):
        """Entity resolution of a mention found in `source`; records where the alias was seen."""
        eid = self.resolve(mention)
        if eid:
            self.add_alias(eid, mention, source)
        return eid

    def entity(self, eid, cls, source, method="extraction", name=None, nameZh=None, aliases=(),
               data_method="extraction", **data):
        """Create the entity, or merge into it if it already exists (entity resolution).
        `method` is for the TYPE triple (e.g. 'rule' when a title -> class dictionary chose the class);
        `data_method` is for name/nameZh/data properties (normally read straight from the source)."""
        assert cls in ONTO["classes"], f"unknown class {cls}"
        old = self.types.get(eid)
        if old is None:
            self.types[eid] = {cls}
            self.facts.append(dict(s=eid, p="rdf:type", o=cls, source=source, method=method))
        elif cls not in old:
            anc_new = reasoner.ancestors(ONTO, cls)
            if any(c in anc_new for c in old):            # new class is more specific: replace
                self.types[eid] = {c for c in old if c not in anc_new} | {cls}
                self.facts.append(dict(s=eid, p="rdf:type", o=cls, source=source, method=method))
            elif not any(cls in reasoner.ancestors(ONTO, c) for c in old):   # unrelated class: keep both (C1 will judge)
                self.types[eid].add(cls)
                self.facts.append(dict(s=eid, p="rdf:type", o=cls, source=source, method=method))
        for key, val in [("name", name), ("nameZh", nameZh)] + list(data.items()):
            if val is not None:
                self.data(eid, key, val, source, data_method)
        for a in [name, nameZh, *aliases]:
            if a:
                self.add_alias(eid, a, source)
        if data.get("url"):
            self.url_index[data["url"]] = eid
        return eid

    def data(self, eid, prop, value, source, method="extraction"):
        why = reasoner.check_triple(ONTO, reasoner.closed_types(ONTO, self.types), eid, prop, value)
        if why:
            self.rejected.append(((eid, prop, value, source), why))
            return
        old = self.attrs[eid].get(prop)
        if old is not None and prop not in MULTI_VALUED:
            return            # single-valued: keep the first value (other names are kept as aliases)
        if old is not None and str(value) in str(old).split("; "):
            return
        self.attrs[eid][prop] = value if old is None else f"{old}; {value}"
        self.facts.append(dict(s=eid, p=prop, o=value, source=source, method=method))

    # --- relations ----------------------------------------------------------
    def rel(self, s, p, o, source, method="extraction", note="", **edge):
        """Add an object-property triple after the ontology domain/range check (C3)."""
        why = reasoner.check_triple(ONTO, reasoner.closed_types(ONTO, self.types), s, p, o)
        if s not in self.types or o not in self.types:
            why = why or f"unknown entity: {s if s not in self.types else o}"
        if why:
            self.rejected.append(((s, p, o, source), why))
            return False
        if any(f["s"] == s and f["p"] == p and f["o"] == o for f in self.facts):
            return True
        self.facts.append(dict(s=s, p=p, o=o, source=source, method=method, note=note, **edge))
        return True

    def rel_first(self, s, candidates, o, source, method="extraction", note=""):
        """Ontology-guided choice of predicate: try the candidates in order; every candidate that
        breaks domain/range is logged as rejected, and the first one that fits is used."""
        for i, p in enumerate(candidates):
            if self.rel(s, p, o, source, method, note):
                return p
            if i + 1 < len(candidates):
                (t, why) = self.rejected[-1]
                self.rejected[-1] = (t, f"{why}  -> fallback to '{candidates[i + 1]}'")
        return None

    def gap(self, source, text):
        self.gaps.append((source, text))


def read(name):
    return (SRC / name).read_text() if (SRC / name).exists() else (DATA / name).read_text()


def source_url(text):
    m = re.search(r"^SOURCE:\s*(\S+)", text, re.M)
    return m.group(1) if m else None


# Topic dictionary (method = rule): keyword pattern -> (id, English name)
TOPICS = [
    (r"zero[- ]trust", "ZeroTrust", "Zero trust"),
    (r"post-quantum", "PostQuantumCryptography", "Post-quantum cryptography"),
    (r"\bAI\b", "AISecurity", "AI and security"),
    (r"secure chips", "SecureChips", "Secure chips"),
    (r"digital identity", "DigitalIdentity", "Digital identity and sovereignty"),
    (r"critical infrastructure", "CriticalInfrastructure", "Critical infrastructure"),
    (r"ICT security hardening", "ICTSecurityHardening", "ICT security hardening"),
    (r"credibility", "InformationCredibility", "Information credibility"),
    (r"public opinion", "SecurityPublicOpinion", "Security public opinion"),
    (r"back(?:s)? ?up|backups", "Backup", "Backup"),
    (r"technical controls", "TechnicalControls", "Technical controls"),
    (r"password", "Passwords", "Passwords"),
    (r"virus", "Antivirus", "Antivirus / malware"),
    (r"incident", "IncidentResponse", "Incident response"),
    (r"continuity", "BusinessContinuity", "Business continuity"),
    (r"personal data", "PersonalData", "Personal data protection"),
    (r"outsourc", "Outsourcing", "Outsourcing security"),
    (r"training", "SecurityTraining", "Security training"),
    (r"licensed software", "SoftwareLicensing", "Licensed software"),
    (r"comply with", "LegalCompliance", "Legal compliance"),
    (r"appropriate use", "AcceptableUse", "Appropriate use of resources"),
    (r"violations", "ViolationHandling", "Handling of violations"),
    (r"committee reviews", "SecurityGovernance", "Security governance"),
    (r"Cloudflare outage", "CloudflareOutage", "Cloudflare outage"),
    (r"cyber ?security|information security", "Cybersecurity", "Cybersecurity"),
]


def tag_topics(kg, subj, text, source):
    """Link subj to every Topic whose keyword appears in text (method=rule)."""
    found = []
    for pat, tid, tname in TOPICS:
        if re.search(pat, text, re.I):
            t = kg.entity("Topic_" + tid, "Topic", source, "rule", name=tname, data_method="rule")
            if tid != "Cybersecurity":
                kg.entity("Topic_Cybersecurity", "Topic", source, "rule", name="Cybersecurity")
                kg.rel(t, "broader", "Topic_Cybersecurity", source, "rule",
                       note="every topic in this KG comes from a cybersecurity source")
            kg.rel(subj, "hasTopic", t, source, "rule", note=f"keyword /{pat}/")
            found.append(t)
    return found


# ===========================================================================
# 2. Manual alias dictionary (names that differ between files; no facts added)
# ===========================================================================
MANUAL_ALIASES = {
    "NTUST": ["National Taiwan University of Science and Technology", "國立臺灣科技大學", "臺灣科大", "Taiwan Tech"],
    "NTU": ["National Taiwan University"],
    "NYCU": ["National Yang Ming Chiao Tung University"],
    "NCKU": ["National Cheng Kung University"],
    "NCHU": ["National Chung Hsing University"],
    "NSYSU": ["National Sun Yat-sen University"],
    "NTUT": ["National Taipei University of Technology"],
    "NCCU": ["National Chengchi University"],
}


# ===========================================================================
# 3. One extractor per source file
# ===========================================================================
def extract_members(kg):
    src = "twisc_ntust_members.txt"
    text = read(src)
    url = source_url(text)
    title_zh = re.search(r"Members of TWISC@NTUST \((.+?)\)", text).group(1)
    kg.entity("TWISC_NTUST", "ResearchCenter", src, name="TWISC@NTUST", nameZh=title_zh,
              aliases=["資通安全研究與教學中心"])
    web = kg.entity("Web_twisc_ntust_members", "Webpage", src, name="TWISC@NTUST members page", url=url)
    kg.rel("TWISC_NTUST", "hasWebsite", web, src)
    kg.entity("NTUST", "University", src, name="NTUST", aliases=MANUAL_ALIASES["NTUST"])

    title_class = [("Distinguished Professor", "DistinguishedProfessor"), ("Associate Professor", "AssociateProfessor"),
                   ("Assistant Professor", "AssistantProfessor"), ("Professor", "FullProfessor")]
    section, n = None, 0
    for line in text.splitlines():
        if re.match(r"^(Center Director|Center Researchers|Full-time Researcher)", line):
            section = line.split(" (")[0]
            continue
        m = re.match(r"^- (\S+): (.+)$", line)
        if not m or section is None:
            continue
        n += 1
        pid, name_zh, rest = f"P{n:02d}", m.group(1), m.group(2)
        title = next((t for t, _ in title_class if rest.startswith(t)), None)
        cls = dict(title_class).get(title, "Researcher")
        if title is None:
            title = section                                   # 'Full-time Researcher'
        kg.entity(pid, cls, src, "rule" if cls else "extraction", name=name_zh, nameZh=name_zh,
                  personId=pid, title=title)
        kg.rel(pid, "directs" if section == "Center Director" else "memberOf", "TWISC_NTUST", src,
               note=f"section '{section}'")
        d = re.search(r"Dept\. of ([^,(]+?)\s*(?:\((.+?)\))?, NTUST", rest)
        if d:
            dname, dzh = d.group(1).strip(), d.group(2)
            did = {"Information Management": "DeptIM",
                   "Computer Science and Information Engineering": "DeptCSIE"}.get(dname, "Dept_" + slug(dname))
            kg.entity(did, "Department", src, name=f"Dept. of {dname}", nameZh=dzh,
                      aliases=[f"Department of {dname}", f"NTUST Dept. of {dname}", f"NTUST|Dept. of {dname}"])
            kg.rel(did, "subOrganizationOf", "NTUST", src, note="'..., NTUST' after the department")
            kg.rel(pid, "memberOf", did, src)
        else:
            kg.gap(src, f"{pid} {name_zh}: no department given ({rest})")
    kg.gap(src, "No research interests, expertise, labs or projects are given for any member.")


def extract_tacc(kg):
    src = "tacc_about.txt"
    text = read(src)
    kg.entity("TACC", "ResearchCenter", src, name="Taiwan Academic Cybersecurity Center", aliases=["TACC"])
    kg.entity("NSTC", "GovernmentAgency", src, name="National Science and Technology Council", aliases=["NSTC"])
    web = kg.entity("Web_tacc_about", "Webpage", src, name="TACC About page", url=source_url(text))
    kg.rel("TACC", "hasWebsite", web, src)
    m = re.search(r"launched by the National Science and Technology Council \(NSTC\) in (\d{4})", text)
    kg.data("TACC", "foundedYear", int(m.group(1)), src)
    kg.rel("TACC", "establishedBy", "NSTC", src)
    phase = re.search(r"Phase 1: (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})", text)
    kg.data("TACC", "description", f"Four-year NSTC program in two-year phases; Phase 1 {phase.group(1)} to {phase.group(2)}", src)
    kg.data("TACC", "phone", re.search(r"\(02\) [\d-]+", text).group(0), src)
    kg.data("TACC", "address", re.search(r"Contact: (.+?);", text).group(1), src)

    block = re.search(r"Member institutions.*?:\s*(.+?)\n- Linked", text, re.S).group(1)
    for inst in [x.strip(" .\n") for x in block.split(";")]:
        abbr = re.search(r"\((\w+)\)", inst)
        name = re.sub(r"\s*\(\w+\)", "", inst)
        eid = kg.link(name, src) or kg.link(abbr.group(1) if abbr else name, src)
        if not eid:
            ab = next((k for k, v in MANUAL_ALIASES.items() if name in v), None)
            eid = ab or slug(name)
        cls = "University" if "University" in name else "Organization"
        kg.entity(eid, cls, src, name=name, aliases=MANUAL_ALIASES.get(eid, []) + ([eid] if eid in MANUAL_ALIASES else []))
        kg.rel_first(eid, ["memberOf", "memberInstitutionOf"], "TACC", src, note="'Member institutions' 2023-2024")
        if cls == "Organization":
            kg.gap(src, f"'{name}' is only typed Organization: the source gives no finer type.")

    progs = re.search(r"Linked programs: (.+)", text).group(1)
    for part in progs.split(";"):
        q = re.search(r'"(.+?)"', part)
        pname = q.group(1) if q else re.sub(r"^\s*the\s+", "", part).strip(" .")
        pname = pname[0].upper() + pname[1:]
        pid = kg.entity("Prog_" + slug(pname), "FundingProgram", src, name=pname)
        kg.rel("TACC", "linkedProgram", pid, src)
    kg.gap(src, "TACC Phase 2 dates are not given; no individual researchers or projects are named on the About page.")

    src = "tacc_index.txt"
    text = read(src)
    zh = re.search(r"TACC \((.+?)\)", text).group(1)
    kg.entity("TACC", "ResearchCenter", src, nameZh=zh)
    url = source_url(text)
    web = kg.entity("Web_tacc_index", "Webpage", src, name="TACC home page", url=url)
    kg.rel("TACC", "hasWebsite", web, src)
    if re.search(r"research center under Taiwan's National Science and Technology Council", text):
        kg.rel("TACC", "subOrganizationOf", "NSTC", src, note="'a research center under NSTC'")

    for date, item in re.findall(r"^- (\d{4}-\d{2}-\d{2}): (.+)$", text, re.M):
        name = re.sub(r"^registration open for the ", "", item)
        name = re.split(r"; | \(|, Nov", name)[0]
        name = name[0].upper() + name[1:]
        eid = kg.entity("Event_" + slug(name)[:50], "AcademicEvent", src, name=name,
                        description=f"TACC news of {date}: {item}")
        loc = re.search(r"\bat (Academia Sinica)|\bin (Paris)", item)
        if loc:
            kg.data(eid, "locationText", loc.group(1) or loc.group(2), src)
        kg.rel("Web_tacc_index", "mentions", eid, src)
        tag_topics(kg, eid, item, src)
        kg.gap(src, f"Event '{name}': organizer not stated.")

    teams = re.search(r"Integrated project teams.*?:\n(.+?)\nAlso shown", text, re.S).group(1)
    for i, line in enumerate(teams.strip().splitlines(), 1):
        m = re.match(r"^- (.+?), (.+?): (.+)$", line)
        inst_name, unit_name, topic = m.groups()
        inst = kg.link(inst_name, src)
        unit = kg.link(f"{inst}|{unit_name}", src) if inst else None
        if unit:
            kg.add_alias(unit, f"{inst_name}, {unit_name}", src)
        if not unit:
            cls = "Department" if unit_name.startswith("Dept.") else "ResearchCenter"
            unit = kg.entity(f"{inst}_{slug(unit_name)}", cls, src, name=f"{unit_name}, {kg.attrs[inst]['name']}",
                             aliases=[f"{inst}|{unit_name}"])
            kg.rel(unit, "subOrganizationOf", inst, src)
        pname = topic[0].upper() + topic[1:]
        proj = kg.entity(f"Project_TACC_{i}", "Project", src, name=pname,
                         description=f"TACC integrated project team: {line[2:]}")
        kg.rel(proj, "conductedBy", unit, src)
        kg.rel(proj, "fundedBy", "TACC", src, "rule",
               note="listed as a TACC integrated project; tacc_about.txt says institutions are funded for integrated projects")
        tag_topics(kg, proj, topic, src)

    logos = re.search(r"Also shown as team logos: (.+?)\.\n", text).group(1)
    for logo in logos.split(";"):
        logo = logo.strip()
        abbr, unit_name = logo.split(" ", 1)
        inst = kg.link(abbr, src)
        unit = kg.link(f"{inst}|{unit_name}", src)
        if unit:
            kg.add_alias(unit, logo, src)
        if not unit:
            cls = "Department" if unit_name.startswith("Dept.") else "ResearchCenter"
            unit = kg.entity(f"{inst}_{slug(unit_name)}", cls, src, name=f"{unit_name}, {kg.attrs[inst]['name']}",
                             aliases=[f"{inst}|{unit_name}", logo])
            kg.rel(unit, "subOrganizationOf", inst, src)
        kg.rel("Web_tacc_index", "mentions", unit, src, note="team logo")
    kg.gap(src, "TACC services, individual projects and project leaders are not listed (empty on the page).")


def extract_twisc(kg):
    src = "twisc_home.txt"
    text = read(src)
    kg.entity("TWISC", "ResearchCenter", src, name="Taiwan Information Security Center", aliases=["TWISC"],
              description="National information security research and teaching center")
    kg.data("TWISC", "foundedYear", int(re.search(r"founded \w+ (\d{4})", text).group(1)), src)
    web = kg.entity("Web_twisc_home", "Webpage", src, name="TWISC home page", url=source_url(text))
    kg.rel("TWISC", "hasWebsite", web, src)
    m = re.search(r"funded by the (National Science Council)'s (information security talent development program)", text)
    kg.entity("NSC", "GovernmentAgency", src, name=m.group(1), aliases=["NSC"])
    prog = kg.entity("Prog_IS_Talent", "FundingProgram", src, name=m.group(2)[0].upper() + m.group(2)[1:])
    kg.rel("TWISC", "fundedBy", prog, src)
    kg.rel(prog, "fundedBy", "NSC", src, note="'the National Science Council's ... program'")
    kg.data("TWISC", "phone", re.search(r"02 \d{4} \d{4}", text).group(0), src)
    kg.data("TWISC", "address", re.search(r"Contact: (.+?); 02", text).group(1), src)

    partners = re.search(r"Partner university centers: (.+?)\.\n", text).group(1)
    for p in [x.strip() for x in partners.split(",")]:
        if kg.link(p, src) == "TWISC_NTUST":
            kg.rel("TWISC_NTUST", "partnerCenterOf", "TWISC", src)
            continue
        uni = kg.link(p, src)
        if not uni:
            uni = kg.entity(p, "University", src, name=p, aliases=[p])
            kg.gap(src, f"Partner '{p}': only the abbreviation is given; the full name is in no source.")
        kg.rel("TWISC", "partnerOf", uni, src, note="the university's partner center is meant; its name is not given")

    for name, zh, desc in re.findall(r"^- (.+?) \((.+?)\): (.+)$", text, re.M):
        proj = kg.entity("Project_TWISC_" + slug(name), "Project", src, name=name, nameZh=zh, description=desc)
        kg.rel(proj, "conductedBy", "TWISC", src)
        tag_topics(kg, proj, name + " " + desc, src)
    kg.gap(src, "TWISC page names no people and no course titles.")


def extract_im(kg):
    src = "ntust_im_dept_home.txt"
    text = read(src)
    kg.entity("DeptIM", "Department", src, name="Dept. of Information Management", nameZh="資訊管理系")
    web = kg.entity("Web_ntust_im_dept_home", "Webpage", src, name="Dept. of Information Management home page",
                    url=source_url(text), description="NOTE: the URL says 'cs' but the content is the IM department")
    kg.rel("DeptIM", "hasWebsite", web, src)
    progs = re.search(r"Programs \(from navigation\): (.+?)\.\n", text).group(1)
    names = [p.strip() for p in re.split(r",\s*", progs)]
    other = re.search(r"(information security certificate program) \((.+?)\)", text)
    for p in names + [other.group(1)]:
        p = re.sub(r"\s*\(.+?\)", "", p)
        nm = f"IM {p} program" if "program" not in p else f"IM {p}"
        pid = kg.entity("Prog_IM_" + slug(p), "AcademicProgram", src, name=nm,
                        nameZh=other.group(2) if p == other.group(1) else None)
        kg.rel("DeptIM", "offersProgram", pid, src)
    m = re.search(r"Contact: ([\d-]+ ext\. \d+); (Management Building), (3rd floor), Room (MA\d+), (.+)", text)
    kg.data("DeptIM", "phone", m.group(1), src)
    kg.data("DeptIM", "address", f"{m.group(2)}, {m.group(3)}, Room {m.group(4)}, {m.group(5)}", src)
    kg.entity("MgmtBuilding", "Building", src, name="Management Building")
    kg.entity("MgmtBuilding_3F", "Floor", src, name="Management Building 3F", floorNumber="3F", floorLevel=3)
    kg.entity("Room_MA305", "Room", src, name="Room " + m.group(4))
    kg.rel("MgmtBuilding_3F", "containedInPlace", "MgmtBuilding", src)
    kg.rel("Room_MA305", "containedInPlace", "MgmtBuilding_3F", src)
    kg.rel("DeptIM", "locatedIn", "Room_MA305", src)
    kg.gap(src, "No faculty names, research areas or labs on the department home page.")


def extract_policy(kg):
    src = "ntust_information_security_policy.txt"
    text = read(src)
    zh = re.search(r"Policy, (國立.+?)\)", text).group(1)
    kg.entity("NTUST_ISP", "Policy", src, name="NTUST Information Security Policy", nameZh=zh,
              aliases=["Information Security Policy", "NTUST 資訊安全政策", "資訊安全政策"], url=source_url(text))
    h = re.search(r"adopted by the Information Security Committee (\S+?); revised (\S+) and (\S+?)\.", text)
    kg.data("NTUST_ISP", "dateAdopted", h.group(1), src)
    kg.data("NTUST_ISP", "dateRevised", h.group(2), src)
    kg.data("NTUST_ISP", "dateRevised", h.group(3), src)
    kg.rel("NTUST_ISP", "governs", "NTUST", src, note="'strengthen NTUST's information security framework'")

    kg.entity("ISC", "Committee", src, name="Information Security Committee", nameZh="資訊安全委員會")
    kg.entity("CIC", "AdministrativeUnit", src, name="Computer and Information Center", nameZh="電子計算機中心",
              aliases=["the Center"])
    kg.entity("Role_NTUST_President", "Role", src, name="President of NTUST", nameZh="校長")
    for u in ("ISC", "CIC"):
        kg.rel(u, "subOrganizationOf", "NTUST", src, "rule", note="unit named as a role in NTUST's own policy")
    kg.rel("ISC", "reviews", "NTUST_ISP", src)
    kg.rel("Role_NTUST_President", "approves", "NTUST_ISP", src, note="approves after committee review")
    kg.rel("Role_NTUST_President", "roleIn", "NTUST", src)

    rules_text = re.search(r"Rules \(summary\): (.+?)\.\n", text).group(1)
    for num, body in re.findall(r"(\d+) (.+?)(?=; \d+ |$)", rules_text):
        rid = f"ISP_Rule{int(num):02d}"
        kg.entity(rid, "PolicyRule", src, name=f"ISP rule {num}: {body}", ruleNumber=int(num), description=body)
        kg.rel(rid, "ruleOf", "NTUST_ISP", src)
        tag_topics(kg, rid, body, src)
        if num == "3":
            for law in re.search(r"comply with the (.+)", body).group(1).split(", "):
                lid = kg.entity("Law_" + slug(law), "Law", src, name=law)
                kg.rel(rid, "compliesWith", lid, src)
    # who is responsible for which rule
    kg.rel("ISC", "responsibleFor", "ISP_Rule01", src, note="rule 1: 'committee reviews and manages'")
    roles = re.search(r"Computer and Information Center \(電子計算機中心\) handles (.+?);", text).group(1)
    MANUAL = {"technical controls": 2, "incident support": 11, "continuity plans": 12, "backups": 13}
    for phrase, num in MANUAL.items():
        assert phrase in roles, phrase
        kg.rel("CIC", "responsibleFor", f"ISP_Rule{num:02d}", src, "rule",
               note=f"MANUAL MAPPING: role text '{phrase}' matched by hand to rule {num}")
    kg.rel("CIC", "responsibleFor", "ISP_Rule10", src, "rule",
           note="MANUAL MAPPING: rule 10 says 'report unremovable viruses to the Center'")


def extract_floor_plan(kg):
    src_note, src = "floor_plan_NOTE.txt", "floor_plan.csv"
    note = read(src_note)
    m = re.search(r'"(醫揚大樓) (樓層總表)"', note)
    kg.entity("IA_Building", "Building", src_note, name="IA Building", nameZh=m.group(1),
              aliases=["IA Building (醫揚大樓)"])
    kg.entity("IA_FloorDirectory", "Signage", src_note, name="IA Building Floor Plan (floor directory sign)",
              nameZh=f"{m.group(1)} {m.group(2)}", aliases=["floor directory", "樓層總表"])
    kg.rel("IA_FloorDirectory", "mentions", "IA_Building", src_note)

    def floor_id(label):
        return "IA_" + label

    with open(DATA / src, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        floors = r["floor"].split("-")                       # '8F-7F' -> ['8F', '7F']
        for f in floors:
            level = -int(f[1:]) if f.startswith("B") else int(f[:-1])
            kg.entity(floor_id(f), "Floor", src, "rule", name=f"IA Building {f}", floorNumber=f, floorLevel=level,
                      data_method="rule")    # '8F-7F' split and B1 -> -1 are our rules
            kg.rel(floor_id(f), "containedInPlace", "IA_Building", src, "rule",
                   note="every floor on the sign belongs to the building named on the sign")
        en, zh = r["unit_en"].strip(), r["unit_zh"].strip()
        # --- KEYWORD RULE for the class (not stated in the data) ---
        if en == "Teachers' Research Office":
            cls, eid = "Room", f"IA_{floors[0]}_TeachersOffice"
            en_name = f"Teachers' Research Office ({floors[0]})"
        else:
            if "Cafeteria" in en:
                cls = "Facility"
            elif en.endswith("Inc."):
                cls = "Company"
            elif "Association" in en:
                cls = "Association"
            elif "Research Center" in en or "Cybersecurity Center" in en or en == "TWISC@NTUST":
                cls = "ResearchCenter"
            else:
                cls = "AdministrativeUnit"
            eid = kg.link(en, src) or kg.link(zh, src) or slug(en)
            en_name = en
        if cls == "Room":   # same name on 4 floors -> the name cannot be an alias of one room
            kg.entity(eid, cls, src, "rule", name=en_name)
            kg.data(eid, "nameZh", zh, src)
        else:
            kg.entity(eid, cls, src, "rule", name=en_name, nameZh=zh, aliases=[en])
        for f in floors:   # one generic row rule; the ontology decides which predicate fits the class
            kg.rel_first(eid, ["locatedIn", "containedInPlace"], floor_id(f), src)
        kg.rel("IA_FloorDirectory", "mentions", eid, src)
    kg.gap(src, "The sign does not say which units belong to NTUST, so no unit is linked to NTUST from the floor plan.")


def extract_tour(kg):
    src = "tour.txt"
    text = read(src)
    url = (DATA / "tour_url.txt").read_text().strip()
    name = re.search(r'VR TOUR LIST - "(.+?)"', text).group(1)     # the share code was removed before publishing
    kg.entity("IA_Tour", "VRTour", "tour_url.txt", name=f"VR tour '{name}'", url=url)
    alias = re.search(r"Building: IA Building \((.+?)\)", text).group(1)      # 醫陽大樓 (typo of 醫揚)
    kg.add_alias("IA_Building", alias, src)

    section = lambda title: re.search(rf"## {title}.*?\n(.+?)(?=\n## |\Z)", text, re.S).group(1)
    # rooms (panoramas) and the places they show
    PLACES = {"R1": ("IA_Entrance", "Place", "IA Building entrance"),
              "R2": ("IA_ElevatorLobby", "Place", "IA Building elevator lobby"),
              "R3": ("Lab_Entrance", "Room", "Lab entrance"),
              "R4": ("Lab_Office", "Room", "Lab (open office)"),
              "R5": ("Lab_MeetingRoom", "Room", "Meeting room")}
    for line in section("ROOMS").splitlines():
        m = re.match(r"^(R\d) \| (.+?) \| (.+)$", line)
        if not m:
            continue
        rid, zh, desc = m.groups()
        pid, pcls, pname = PLACES[rid]
        kg.entity(rid, "VRPanorama", src, name=f"{rid} {pname}", description=desc, verified=True)
        kg.data(rid, "nameZh", zh, src)          # the zh title is an alias of the PLACE, not of the panorama
        kg.rel(rid, "panoramaInTour", "IA_Tour", src)
        kg.entity(pid, pcls, src, name=pname, nameZh=zh)
        kg.rel(rid, "panoramaOf", pid, src)
        kg.rel(pid, "containedInPlace", "IA_Building", src, note="tour header 'Building: IA Building'")
        if pcls == "Room":
            kg.gap(src, f"{rid} {pname}: floor and owning organization are not stated.")
        if "OUISA Coffee next to entrance" in desc:
            kg.entity("OUISA_Coffee", "Facility", src, name="OUISA Coffee")
            kg.rel("OUISA_Coffee", "nextTo", pid, src)
        if "floor directory" in desc:
            kg.rel(rid, "depicts", "IA_FloorDirectory", src, note="the sign is visible in the panorama (not a tag)")
        if re.search(r"plaque \(TWISC\)", desc):
            plaque = re.search(r"Lab on the plaque in R3: (.+)", text).group(1)
            kg.rel(rid, "depicts", "TWISC_NTUST", src,
                   note=f"plaque in the panorama, not a tag; header: '{plaque}'")

    # hotspots
    for a, b, icon, status in re.findall(r"^(R\d) -> (R\d) \| (.+?)\s*\| \[(\w+)\]", section("HOTSPOTS"), re.M):
        kg.rel(a, "leadsTo", b, src, icon=icon.strip(), verified=(status == "VERIFIED"))
    kg.gap(src, "Zenith/floor of each panorama not checked for hidden hotspots.")

    # tags
    TALKS = {   # tag -> what it talks about (hand-written from the 'what it talks about' column)
        "T1": [("IA_Entrance", None)],
        "T2": [("Topic_CloudflareOutage", ("Topic", "Cloudflare outage"))],
        "T4": [("Event_WeeklyLabMeeting", ("Meeting", "Weekly lab meeting"))],
        "T6": [("BasketballCourt", ("Facility", "Basketball court")), ("VolleyballCourt", ("Facility", "Volleyball court"))],
    }
    for line in section("TAGS").splitlines():
        m = re.match(r"^(T\d) \| (R\d) \| (\w+) \| (.+?) \| (.+?) \| (.+)$", line)
        if not m:
            continue
        tid, room, ttype, title, about, status = m.groups()
        kg.entity(tid, ttype + "Tag", src, "rule", name=f"{tid} {ttype} tag: {title}", tagType=ttype,
                  description=f"{about}. Status: {status}", verified=status.startswith("[VERIFIED]"))
        kg.rel(room, "hasTag", tid, src)
        targets = list(TALKS.get(tid, []))
        if tid == "T5":                                      # resolve by title: 'NTUST 資訊安全政策 (...)'
            targets = [(kg.link(title.split(" (")[0], src), None)]
        if tid == "T3":                                      # resolve by name AND by URL
            u = re.search(r"https?://\S+", about).group(0)
            org = kg.link(re.search(r"^(.+?) website", about).group(1), src)
            kg.add_alias(kg.url_index[u], title, src)   # '臺灣資安科技研究中心網站' = the website
            targets = [(org, None), (kg.url_index.get(u), None)]
        for eid, new in targets:
            if new:
                kg.entity(eid, new[0], src, name=new[1])
            kg.rel(tid, "talksAbout", eid, src)
        if tid == "T2":
            kg.entity("Topic_Cybersecurity", "Topic", src, name="Cybersecurity")
            kg.rel("Topic_CloudflareOutage", "broader", "Topic_Cybersecurity", src, note="'cybersecurity topic'")
        if tid == "T4":
            if "每周三" in title:
                kg.data("Event_WeeklyLabMeeting", "recurrence", "weekly on Wednesday", src)
            kg.gap(src, "T4 weekly lab meeting: which lab/organization holds it is not stated.")
        if tid == "T5":
            kg.data("NTUST_ISP", "pageCount", int(re.search(r"(\d+) pages", title).group(1)), src)
        if tid == "T6":
            for f in ("BasketballCourt", "VolleyballCourt"):
                kg.rel(f, "nextTo", "IA_Building", src, note="'campus sports facilities next to the building'")
            kg.gap(src, "T6 item descriptions are small text and were not re-read.")
        if tid == "T1":
            kg.gap(src, "T1 '了解更多' button target not opened.")
        if tid == "T3":
            kg.gap(src, "T3 web tag opens a blank frame in the published tour.")


# ===========================================================================
# 4. Build, infer, check, export
# ===========================================================================
def build():
    kg = KG()
    for k, aliases in MANUAL_ALIASES.items():          # alias table entries only; entities come from sources
        for a in aliases + [k]:
            kg.alias[norm(a)] = k
            kg.alias_rows.append((a, k, "manual alias"))
    # order matters only for entity resolution: organizations first, VR tour last
    extract_members(kg)
    extract_tacc(kg)
    extract_twisc(kg)
    extract_im(kg)
    extract_policy(kg)
    extract_floor_plan(kg)
    extract_tour(kg)

    # inference (R1-R6) on object triples; R7 through closed types
    obj_facts = [f for f in kg.facts if reasoner.is_object_property(ONTO, f["p"])]
    inferred = reasoner.infer(ONTO, obj_facts)
    kg.facts += inferred
    violations = reasoner.check_constraints(ONTO, [f for f in kg.facts if f["p"] != "rdf:type"], kg.types)
    return kg, inferred, violations


def to_networkx(kg):
    tc = reasoner.closed_types(ONTO, kg.types)
    g = nx.MultiDiGraph()
    for e, cs in kg.types.items():
        a = {k: v for k, v in kg.attrs[e].items()}
        g.add_node(e, cls="|".join(sorted(cs)), classes="|".join(sorted(tc[e] - {"Thing"})),
                   name=a.pop("name", e), **{k: v for k, v in a.items()})
    for f in kg.facts:
        if reasoner.is_object_property(ONTO, f["p"]):
            extra = {k: v for k, v in f.items() if k not in ("s", "p", "o") and v not in (None, "")}
            g.add_edge(f["s"], f["o"], key=f["p"], predicate=f["p"], **extra)
    return g


def load_kg(path=OUT / "kg.graphml"):
    """Used by later phases."""
    return nx.read_graphml(path, force_multigraph=True)


def export(kg, g, violations):
    nx.write_graphml(g, OUT / "kg.graphml")
    with open(OUT / "triples.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject", "predicate", "object", "source", "method", "rule", "note"])
        for f in kg.facts:
            note = f.get("note") or f.get("because") or ""
            if f.get("icon"):
                note = f"icon: {f['icon']}; verified: {f['verified']}"
            w.writerow([f["s"], f["p"], f["o"], f["source"], f["method"], f.get("rule", ""), note])
    tc = reasoner.closed_types(ONTO, kg.types)
    aliases = defaultdict(set)
    for a, e, _ in kg.alias_rows:
        aliases[e].add(a)
    with open(OUT / "nodes.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "class", "all_classes", "name", "nameZh", "aliases", "data_properties"])
        for e in sorted(kg.types):
            a = dict(kg.attrs[e])
            w.writerow([e, "|".join(sorted(kg.types[e])), "|".join(sorted(tc[e] - {"Thing"})), a.pop("name", ""),
                        a.pop("nameZh", ""), " | ".join(sorted(aliases[e] - {e})), json.dumps(a, ensure_ascii=False)])
    with open(OUT / "alias_table.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["alias", "canonical_id", "canonical_name", "seen_in"])
        for a, e, s in sorted(kg.alias_rows, key=lambda r: (r[1], r[0])):
            if e in kg.types:
                w.writerow([a, e, kg.attrs[e].get("name", e), s])
    with open(OUT / "rejected_triples.log", "w") as fh:
        fh.write("# Triples refused by the ontology check (reasoner.check_triple, constraint C3)\n")
        fh.write(f"# count: {len(kg.rejected)}\n")
        for (s, p, o, src), why in kg.rejected:
            fh.write(f"({s} {p} {o})  source={src}  REASON: {why}\n")
        fh.write("\n# Whole-graph constraint check after inference (C1 disjoint, C2 cardinality, C3, C4)\n")
        fh.write(f"# violations: {len(violations)}\n")
        for cid, msg in violations:
            fh.write(f"{cid}: {msg}\n")
    with open(OUT / "gaps.log", "w") as fh:
        fh.write("# What the sources do NOT say (therefore the KG does not say it either)\n")
        for src, t in kg.gaps:
            fh.write(f"[{src}] {t}\n")


def report(kg, g, inferred, violations):
    tc = reasoner.closed_types(ONTO, kg.types)
    print("=" * 78)
    print("ENTITY RESOLUTION - entities named differently in more than one place")
    print("=" * 78)
    by_e = defaultdict(list)
    for a, e, s in kg.alias_rows:
        if e in kg.types:
            by_e[e].append((a, s))
    for e, items in sorted(by_e.items()):
        srcs = {s for _, s in items if s != "manual alias"}
        forms = {norm(a) for a, _ in items}
        if len(srcs) >= 2 and len(forms) >= 2:
            shown = sorted({a for a, _ in items if "|" not in a})   # '|' = internal lookup key
            print(f"  {e:<22} <- {', '.join(shown)}")
            print(f"  {'':<22}    seen in: {', '.join(sorted(srcs))}")

    print("\n" + "=" * 78)
    print(f"KG SIZE: {g.number_of_nodes()} nodes, {g.number_of_edges()} edges (object triples), "
          f"{sum(1 for f in kg.facts if f['p'] == 'rdf:type')} type triples, "
          f"{sum(1 for f in kg.facts if f['p'] != 'rdf:type' and not reasoner.is_object_property(ONTO, f['p']))} data-property triples")
    print("=" * 78)
    print("\nNodes per class (most specific asserted class; a node can be counted once):")
    spec = Counter(c for cs in kg.types.values() for c in cs)
    top = Counter()
    for e, cs in tc.items():
        for c in ONTO["disjoint"]:
            if c in cs:
                top[c] += 1
    for c in ONTO["disjoint"]:
        subs = {k: v for k, v in spec.items() if c in reasoner.ancestors(ONTO, k)}
        detail = ", ".join(f"{k} {v}" for k, v in sorted(subs.items(), key=lambda x: -x[1]))
        print(f"  {c:<14} {top[c]:>4}   ({detail})")
    print("\nEdges per relation (extraction / rule / inferred):")
    cnt = defaultdict(Counter)
    for f in kg.facts:
        if reasoner.is_object_property(ONTO, f["p"]):
            cnt[f["p"]][f["method"]] += 1
    tot = Counter()
    for p in sorted(cnt, key=lambda p: -sum(cnt[p].values())):
        c = cnt[p]
        tot.update(c)
        print(f"  {p:<20} {sum(c.values()):>4}   ({c['extraction']} / {c['rule']} / {c['inferred']})")
    print(f"  {'TOTAL':<20} {sum(tot.values()):>4}   ({tot['extraction']} / {tot['rule']} / {tot['inferred']})")
    by_rule = Counter(f["rule"] for f in inferred)
    print(f"\nInferred by rule: {dict(sorted(by_rule.items()))}")
    print(f"Rejected by domain/range check (C3): {len(kg.rejected)}  -> kg/rejected_triples.log")
    print(f"Constraint violations after inference: {len(violations)}")
    for v in violations:
        print("   ", v)
    print(f"Gaps logged: {len(kg.gaps)}  -> kg/gaps.log")
    print("Wrote kg/kg.graphml, triples.csv, nodes.csv, alias_table.csv")


def main():
    kg, inferred, violations = build()
    g = to_networkx(kg)
    export(kg, g, violations)
    report(kg, g, inferred, violations)


if __name__ == "__main__":
    main()
