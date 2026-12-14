# IA Building Cybersecurity Ontology: design and reasoning

Files in this folder:

| File | What it is |
|---|---|
| `build_ontology.py` | Single place where classes, properties and rules are defined. Writes the files below. |
| `ontology.json` | The ontology in the format the Python pipeline reads. |
| `ontology.ttl` | The same ontology as OWL/RDF (Turtle), written with rdflib. Opens in Protégé. |
| `reasoner.py` | Forward-chaining reasoner (rules R1-R7, constraints C1-C4) + worked examples + owlrl cross-check. |
| `draw_ontology.py` | Draws `ontology_diagram.png` (= `ontology_hierarchy.png` + `ontology_relations.png`). |
| `mapping.csv` | Raw data field -> class / relation / instance, with method (extraction or rule). |

The ontology was designed **before** extracting any data, from two inputs only: the questions the
graph must answer (section 1) and the *kinds* of things that appear in the files in `data/`.

---

## 1. Purpose and competency questions

The domain is the IA Building (醫揚大樓) at NTUST, the cybersecurity units on its 2nd floor
(TWISC@NTUST and the Taiwan Academic Cybersecurity Center), their people, projects and programs,
the NTUST Information Security Policy, and a VR tour of the building made with iStaging VR Maker.

The ontology must make these questions answerable (they are also the evaluation questions in `rag/comparison.md`):

| # | Competency question | Classes / relations it needs |
|---|---|---|
| Q1 | Who directs TWISC@NTUST, and which department and university is the director affiliated with? | `Person`, `ResearchCenter`, `Department`, `University`; `directs`, `memberOf`, `subOrganizationOf`, rule R3 -> `affiliatedWith` |
| Q2 | How many TWISC@NTUST members are in the Dept. of Information Management, how many in CSIE? | `memberOf`, `hasMember` (R2), the `Professor` hierarchy |
| Q3 | Which NTUST department is a TACC integrated project team, and how many TWISC@NTUST members belong to it? | `Project`, `conductedBy`, `fundedBy`, `memberOf` (3 hops) |
| Q4 | In the NTUST Information Security Policy, which unit supports technical controls and backups, and who approves the policy? | `Policy`, `PolicyRule`, `ruleOf`, `responsibleFor`, `Role`, `approves`, `Topic` |
| Q5 | Which VR room has a tag for the document that assigns backups to a unit, and how many clicks from the entrance is it? | `VRPanorama`, `VRTag`, `leadsTo`, `hasTag`, `talksAbout`, + the Q4 path |
| (spare) | On which floor is TWISC@NTUST, and which other cybersecurity unit shares that floor? | `Floor`, `locatedIn`, `containedInPlace`, R4 |

## 2. Design principles

1. **Only what the sources can fill.** A class or property exists because (a) a competency question needs it and
   (b) at least one file in `data/` contains instances of it. We did not add `researchInterest`, `Lab`, `Course`
   or `Publication`: the sources contain no such data, and an empty class would invite guessing.
2. **Abstraction level = the level at which questions differ.** We stop splitting when two kinds of things would be
   queried the same way. Example: we do not make `Cafeteria` and `SportsCourt` classes; both are `Facility`.
   But we *do* split `Professor` by rank, because Q2-style questions count and filter by rank, and we split
   `VRTag` by iStaging type, because "all Web tags" is a natural query and the six types are fixed by the tool.
3. **Agents, places and documents never mix** (disjointness C1). A row of the floor directory can be an
   organization (TWISC@NTUST), a room (Teachers' Research Office) or a facility (IA Cafeteria). Typing them all as
   `Organization` would make "how many organizations are in the building?" wrong.
4. **One generic part-whole property with strict sub-properties.** `partOf` is transitive and generic;
   `subOrganizationOf` (Organization -> Organization), `containedInPlace` (Place -> Place), `ruleOf`
   (PolicyRule -> Policy) and `panoramaInTour` are its sub-properties. The sub-properties keep domain/range checks
   strict, while R5 lifts them to `partOf` so one query can still ask "everything that is part of X".
5. **Provenance on every fact.** Every triple carries `source` (file name) and `method`:
   `extraction` (read directly from the text), `rule` (a hand-written mapping rule, e.g. title -> class),
   `inferred` (produced by the reasoner; its `source` is the union of its premises' sources).
6. **Reuse first.** Where schema.org has a matching term we align to it (section 6); a new term is added only when
   schema.org has nothing with the right meaning.

## 3. Classes and hierarchy

![ontology diagram](ontology_diagram.png)

### Changes compared with the suggested starting design, and why

| Change | Why |
|---|---|
| `Program` moved **out of** `Organization` into its own top class with `AcademicProgram` and `FundingProgram` | A master's program or a national funding program has no members, no address and no staff; it is *offered* or *run* by an organization. Keeping it under `Organization` would let `memberOf` point to a degree program. |
| Added `Project` | TACC lists integrated *projects* run by departments/centers, TWISC lists projects. A project is different from both the organization that runs it and the program that funds it. |
| Added `AdministrativeUnit`, `Committee`, `GovernmentAgency`, `Association` under `Organization` | Needed to type every floor-directory row (incubator, IP office, alumni association) and the policy roles (Information Security Committee, Computer and Information Center), plus NSTC / NSC. |
| Added `DistinguishedProfessor` ⊑ `FullProfessor` | One member has this title. It is a rank *above* professor, so every query for full professors must include it; a subclass does that automatically (R7). |
| Added `Role` | The policy says "the President approves", without naming a person. A `Role` lets us state this without inventing who the president is. |
| Added `Facility`; `Room` covers "Teachers' Research Office" | Rows of the floor directory that are spaces, not organizations (decision 2026-12-14). |
| Added `PolicyRule`, `Law`, `Signage` under `Document` | Q4 needs the *rule* that mentions backups, not just the policy; rule 3 names four laws; the floor directory sign is the bridge between VR room R2 and the floor plan data. |
| Replaced `floorOf` by `containedInPlace` | One transitive property for Room -> Floor -> Building lets R1 derive "room is in building" across any number of levels, and it is exactly schema.org's `containedInPlace`. |
| `Event` split into `Meeting` and `AcademicEvent` | The weekly lab meeting (VR tag T4) and the TACC workshops/forums are different kinds of events. |
| `Webpage` kept; no `Video` / `Photo` class | The VR tag subclass already says it is a video or image tag; there is no other data about the media files. |

### Persons
Sources give only Chinese names, no English names. Persons therefore have `nameZh` (and `name` = the same
Chinese string) plus an ID `personId` = P01...P14 in page order. **No romanization is generated**
(decision 2026-12-14), because an automatic pinyin form would differ from how each person writes their own name.

### Class table (generated from ontology.json)

<!-- AUTO:CLASSES -->
| Class | is-a | schema.org alignment | Meaning |
|---|---|---|---|
| `Organization` | Thing | equivalent schema:Organization | Any organized group: university, department, center, office, company, agency. |
| &nbsp;&nbsp;&nbsp;`University` | Organization | equivalent schema:CollegeOrUniversity | A degree-granting university, e.g. NTUST. |
| &nbsp;&nbsp;&nbsp;`Department` | Organization | subClassOf schema:Organization | An academic department inside a university. |
| &nbsp;&nbsp;&nbsp;`ResearchCenter` | Organization | subClassOf schema:ResearchOrganization | A center whose own name or page says it does research (e.g. TWISC@NTUST, TACC). |
| &nbsp;&nbsp;&nbsp;`AdministrativeUnit` | Organization | subClassOf schema:Organization | An office or service unit (incubator, technology transfer, IT center). |
| &nbsp;&nbsp;&nbsp;`Committee` | Organization | subClassOf schema:Organization | A decision body, e.g. the Information Security Committee. |
| &nbsp;&nbsp;&nbsp;`GovernmentAgency` | Organization | equivalent schema:GovernmentOrganization | A government body, e.g. NSTC. |
| &nbsp;&nbsp;&nbsp;`Company` | Organization | equivalent schema:Corporation | A private company, e.g. Onyx Healthcare Inc. |
| &nbsp;&nbsp;&nbsp;`Association` | Organization | subClassOf schema:Organization | A membership association, e.g. the alumni association. |
| `Person` | Thing | equivalent schema:Person | A named human being. |
| &nbsp;&nbsp;&nbsp;`Professor` | Person | new | A person with a professor title (schema.org only has jobTitle text). |
| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;`FullProfessor` | Professor | new | Title 'Professor'. |
| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;`DistinguishedProfessor` | FullProfessor | new | Title 'Distinguished Professor' (a full professor with an honorary rank). |
| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;`AssociateProfessor` | Professor | new | Title 'Associate Professor'. |
| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;`AssistantProfessor` | Professor | new | Title 'Assistant Professor'. |
| &nbsp;&nbsp;&nbsp;`Researcher` | Person | new | A person with a researcher position but no professor title. |
| `Role` | Thing | closeMatch schema:OrganizationRole | A position named without a person, e.g. 'President of NTUST'. |
| `Place` | Thing | equivalent schema:Place | A physical location. |
| &nbsp;&nbsp;&nbsp;`Building` | Place | subClassOf schema:Place | A building, e.g. the IA Building. |
| &nbsp;&nbsp;&nbsp;`Floor` | Place | new | One floor of a building (schema.org only has the floorLevel property). |
| &nbsp;&nbsp;&nbsp;`Room` | Place | closeMatch schema:Room | A room or set of rooms, e.g. Teachers' Research Office, Room MA305, the lab. |
| &nbsp;&nbsp;&nbsp;`Facility` | Place | subClassOf schema:Place | A shared facility: cafeteria, coffee shop, sports court. |
| `VRTour` | Thing | subClassOf schema:CreativeWork | A published iStaging VR tour. |
| `VRPanorama` | Thing | subClassOf schema:ImageObject | One 360-degree panorama (= one room/scene) of a VR tour. |
| `VRTag` | Thing | new | An information tag placed inside a panorama. |
| &nbsp;&nbsp;&nbsp;`SingleTag` | VRTag | new | iStaging tag type 'Single' (one text card). |
| &nbsp;&nbsp;&nbsp;`MultiTag` | VRTag | new | iStaging tag type 'Multi' (several items in one tag). |
| &nbsp;&nbsp;&nbsp;`VideoTag` | VRTag | new | iStaging tag type 'Video'. |
| &nbsp;&nbsp;&nbsp;`ImageTag` | VRTag | new | iStaging tag type 'Image'. |
| &nbsp;&nbsp;&nbsp;`WebTag` | VRTag | new | iStaging tag type 'Web' (embedded web page). |
| &nbsp;&nbsp;&nbsp;`PDFTag` | VRTag | new | iStaging tag type 'PDF'. |
| `Document` | Thing | subClassOf schema:CreativeWork | A written or published work. |
| &nbsp;&nbsp;&nbsp;`Policy` | Document | subClassOf schema:CreativeWork | An official policy, e.g. the NTUST Information Security Policy. |
| &nbsp;&nbsp;&nbsp;`PolicyRule` | Document | new | One numbered rule inside a Policy. |
| &nbsp;&nbsp;&nbsp;`Webpage` | Document | equivalent schema:WebPage | A web page (our source summaries come from web pages). |
| &nbsp;&nbsp;&nbsp;`Law` | Document | equivalent schema:Legislation | A law, e.g. the Personal Data Protection Act. |
| &nbsp;&nbsp;&nbsp;`Signage` | Document | new | A physical sign, e.g. the IA Building floor directory. |
| `Program` | Thing | new | A long-running scheme (education or funding), not an organization. |
| &nbsp;&nbsp;&nbsp;`AcademicProgram` | Program | equivalent schema:EducationalOccupationalProgram | A degree or certificate program, e.g. master's program. |
| &nbsp;&nbsp;&nbsp;`FundingProgram` | Program | closeMatch schema:FundingScheme | A government funding or development program. |
| `Project` | Thing | equivalent schema:Project | A concrete research or development project. |
| `Topic` | Thing | subClassOf schema:DefinedTerm | A subject, e.g. zero trust, backups, Cloudflare outage. |
| `Event` | Thing | equivalent schema:Event | Something that happens at a time. |
| &nbsp;&nbsp;&nbsp;`Meeting` | Event | new | A (recurring) meeting, e.g. the weekly lab meeting. |
| &nbsp;&nbsp;&nbsp;`AcademicEvent` | Event | new | A workshop, forum or conference. |
<!-- /AUTO:CLASSES -->

## 4. Relations (object properties) and data properties

Domain and range are written as `A | B` when either class is allowed. Characteristics: T = transitive,
S = symmetric, F = functional. "sub of" = sub-property (R5 lifts facts to the super-property).

<!-- AUTO:OBJECT -->
| Property | Domain | Range | Char. | Inverse / sub of | Alignment | Meaning |
|---|---|---|---|---|---|---|
| `memberOf` | Person | Organization |  | inverse hasMember | subPropertyOf schema:memberOf | Person belongs to an organization. |
| `hasMember` | Organization | Person |  | inverse memberOf | equivalent schema:member | Inverse of memberOf. |
| `directs` | Person | ResearchCenter |  | sub of memberOf | new | Person is the director of a research center (a director is also a member). |
| `affiliatedWith` | Person | Organization |  |  | equivalent schema:affiliation | Derived by rule R3 only. **(inferred only)** |
| `subOrganizationOf` | Organization | Organization | T | sub of partOf | equivalent schema:parentOrganization | Organization is a unit of a larger organization. |
| `memberInstitutionOf` | Organization | Organization |  |  | subPropertyOf schema:memberOf | Institution is a member of a consortium or program center (e.g. NTUST in TACC). |
| `partnerOf` | Organization | Organization | S |  | new | Two organizations work together. |
| `partnerCenterOf` | ResearchCenter | ResearchCenter |  | sub of partnerOf | new | A university center belongs to a national center's partner network (TWISC@NTUST -> TWISC). |
| `establishedBy` | Organization | Organization |  |  | equivalent schema:founder | Who launched/founded the organization. |
| `fundedBy` | Organization &#124; Project &#124; Program | Organization &#124; Program |  |  | equivalent schema:funder | Who or which program pays for it. |
| `offersProgram` | Organization | AcademicProgram |  |  | closeMatch schema:provider (inverse) | Department offers a degree/certificate program. |
| `linkedProgram` | Organization | FundingProgram |  |  | new | Organization is linked to a national program (as stated on its page). |
| `conductedBy` | Project | Organization |  |  | new | Which organization runs the project. |
| `hasWebsite` | Organization | Webpage |  |  | closeMatch schema:url | Official web page of the organization. |
| `roleIn` | Role | Organization |  |  | new | The organization a role belongs to (President -> NTUST). |
| `partOf` | Thing | Thing | T |  | closeMatch schema:isPartOf | Generic part-whole; parent of the more specific part-of properties. |
| `containedInPlace` | Place | Place | T | sub of partOf | equivalent schema:containedInPlace | Room in Floor, Floor in Building. |
| `locatedIn` | Organization &#124; Event | Place |  |  | equivalent schema:location | Where an organization or event is. |
| `nextTo` | Place | Place | S |  | new | Two places are next to each other. |
| `ruleOf` | PolicyRule | Policy |  | sub of partOf | subPropertyOf schema:isPartOf | A numbered rule belongs to a policy. |
| `governs` | Policy | Organization |  |  | closeMatch schema:legislationJurisdiction | The organization the policy applies to. |
| `responsibleFor` | Organization | PolicyRule |  |  | new | The unit that carries out a policy rule. |
| `reviews` | Organization | Policy |  |  | new | The body that reviews the policy. |
| `approves` | Role &#124; Person | Policy |  |  | new | Who approves the policy. |
| `compliesWith` | Policy &#124; PolicyRule | Law |  |  | new | Policy rule requires compliance with a law. |
| `hasTopic` | Project &#124; Event &#124; Document &#124; Organization | Topic |  |  | subPropertyOf schema:about | Main subject. |
| `broader` | Topic | Topic |  |  | equivalent skos:broader | Topic hierarchy (Cloudflare outage -> cybersecurity). |
| `mentions` | Document | Thing |  |  | equivalent schema:mentions | A document/sign names this entity. |
| `panoramaInTour` | VRPanorama | VRTour |  | sub of partOf | subPropertyOf schema:isPartOf | Panorama belongs to a tour. |
| `leadsTo` | VRPanorama | VRPanorama |  |  | new | A hotspot: clicking it in the source panorama opens the target. Directed, NOT symmetric. |
| `hasTag` | VRPanorama | VRTag |  | inverse tagIn | new | Panorama contains this tag. |
| `tagIn` | VRTag | VRPanorama | F | inverse hasTag | new | Inverse of hasTag; exactly one per tag (C2). |
| `talksAbout` | VRTag | Organization &#124; Document &#124; Topic &#124; Place &#124; Event |  |  | subPropertyOf schema:about | What the tag content is about. |
| `depicts` | VRPanorama | Thing |  |  | equivalent wd:P180 | Something visible in the panorama itself (not in a tag), e.g. the TWISC plaque. |
| `panoramaOf` | VRPanorama | Place |  |  | equivalent schema:contentLocation | The place the panorama was taken in. |
<!-- /AUTO:OBJECT -->

### Data properties

<!-- AUTO:DATA -->
| Property | Domain | Type (xsd) | Alignment | Meaning |
|---|---|---|---|---|
| `name` | Thing | string | schema:name | English name (or the Chinese name when no English name exists). |
| `nameZh` | Thing | string | schema:alternateName | Chinese name, kept as a label next to the English name. |
| `personId` | Person | string | schema:identifier | Our ID (P01...). Persons have no English name in the sources. |
| `title` | Person | string | schema:jobTitle | Title as written in the source, e.g. 'Associate Professor'. |
| `foundedYear` | Organization | gYear | schema:foundingDate | Year of founding / launch. |
| `phone` | Organization | string | schema:telephone | Phone number as written. |
| `address` | Organization &#124; Place | string | schema:address | Postal address as written. |
| `url` | Thing | anyURI | schema:url | Web address. |
| `floorNumber` | Floor | string | new | Label on the sign: '11F', '2F', 'B1'. |
| `floorLevel` | Floor | integer | schema:floorLevel | Number for sorting: B1 = -1, 1F = 1. |
| `tagType` | VRTag | string | new | One of: Single, Multi, Video, Web, Image, PDF (must match the tag subclass). |
| `description` | Thing | string | schema:description | Short free text from the source. |
| `startDate` | Event &#124; Program &#124; Organization | date | schema:startDate | Start date. |
| `endDate` | Event &#124; Program &#124; Organization | date | schema:endDate | End date. |
| `dateAdopted` | Policy | date | schema:dateCreated | Date first adopted. |
| `dateRevised` | Policy | date | schema:dateModified | Date of a revision (can repeat). |
| `ruleNumber` | PolicyRule | integer | schema:position | Number of the rule inside its policy. |
| `pageCount` | Document | integer | schema:numberOfPages | Number of pages. |
| `recurrence` | Event | string | schema:eventSchedule | e.g. 'weekly, Wednesday'. |
| `locationText` | Event | string | new | Location as free text when no Place entity exists. |
| `verified` | Thing | boolean | new | True if the item was checked by hand in the published tour. |
<!-- /AUTO:DATA -->

Notes:
* The `leadsTo` edge also stores two attributes in the KG: `icon` (text, e.g. "up arrow at the side door") and
  `verified` (true for the 10 hotspots checked in the published tour). In RDF these would need reification, so they
  are kept as edge attributes in NetworkX and as columns in `triples.csv`.
* `leadsTo` is deliberately **not** symmetric: in iStaging a hotspot is one-way. The tour happens to have a way
  back for every hotspot, but that is a fact about this tour (checked in PHASE 2), not a rule.

## 5. Rules and constraints, each with a worked example

Run `python ontology/reasoner.py` to reproduce every example below. The input is 11 facts taken from the data
files (`P01` = 查士朝, `P02` = 賴源正, `DeptIM` = Dept. of Information Management).

| ID | Kind | Rule | Worked example: a NEW fact |
|---|---|---|---|
| R1 | transitive | `partOf`, `containedInPlace`, `subOrganizationOf` are transitive | (Teachers' Research Office @10F `containedInPlace` IA_10F) + (IA_10F `containedInPlace` IA_Building) => **Teachers' Research Office @10F `containedInPlace` IA_Building** [floor_plan.csv] |
| R2 | inverse | `memberOf` ⇔ `hasMember`; `hasTag` ⇔ `tagIn` | (P02 `memberOf` DeptIM) => **DeptIM `hasMember` P02**; (R5 `hasTag` T5) => **T5 `tagIn` R5** |
| R3 | property chain | `memberOf` ∘ `subOrganizationOf` ⇒ `affiliatedWith` (and `affiliatedWith` ∘ `subOrganizationOf` ⇒ `affiliatedWith`) | (P02 `memberOf` DeptIM) + (DeptIM `subOrganizationOf` NTUST) => **P02 `affiliatedWith` NTUST** [twisc_ntust_members.txt] |
| R4 | property chain | `locatedIn` ∘ `containedInPlace` ⇒ `locatedIn` | (TWISC_NTUST `locatedIn` IA_2F) + (IA_2F `containedInPlace` IA_Building) => **TWISC_NTUST `locatedIn` IA_Building** |
| R5 | sub-property | `directs` ⊑ `memberOf`; `containedInPlace`, `subOrganizationOf`, `ruleOf`, `panoramaInTour` ⊑ `partOf`; `partnerCenterOf` ⊑ `partnerOf` | (P01 `directs` TWISC_NTUST) => **P01 `memberOf` TWISC_NTUST**, which then gives (R2) **TWISC_NTUST `hasMember` P01**: two rules chained |
| R6 | symmetric | `partnerOf`, `nextTo` | (TWISC_NTUST `partnerOf` TWISC) => **TWISC `partnerOf` TWISC_NTUST** |
| R7 | subclass | type inheritance along is-a | P02 : `DistinguishedProfessor` => **P02 : `FullProfessor`, `Professor`, `Person`** |
| C1 | disjoint | the 12 top-level classes are pairwise disjoint | Test: typing TWISC as a `Person` is reported as a violation |
| C2 | cardinality | each `VRTag` is `tagIn` exactly one `VRPanorama` | Test: adding (R4 `hasTag` T5) is reported: T5 would be in 2 panoramas |
| C3 | domain/range | a triple must fit its property's domain and range | Test: (TWISC_NTUST `memberOf` NTUST) is rejected: `memberOf` needs a `Person` |
| C4 | value check | `tagType` must match the tag's subclass | Test: a `PDFTag` with tagType "Web" is reported |

From 11 input facts the reasoner derives 16 new facts. The standard OWL 2 RL reasoner **owlrl**, run on
`ontology.ttl` + the same 11 facts, derives all 16 as well (cross-check printed by `reasoner.py`).

**Open world vs. closed world.** In OWL, `rdfs:domain` does not reject anything: (TWISC_NTUST `memberOf` NTUST)
would make an OWL reasoner conclude that TWISC_NTUST is a `Person`, and then C1 makes the ontology inconsistent.
For data cleaning we want the closed-world reading instead: a triple that does not fit is *rejected and logged*
(C3). `kg/build_kg.py` uses `check_triple()` from `reasoner.py` for this. Both readings are shown in the demo.

## 6. Reuse and alignment

We align with **schema.org** (classes and properties for organizations, people, places, events and creative works),
**SKOS** (`broader`, and `closeMatch` for partial matches) and one **Wikidata** property (`P180` *depicts*).

| Alignment kind | Meaning | Classes |
|---|---|---|
| equivalent (`owl:equivalentClass`) | same meaning | Organization = schema:Organization, University = schema:CollegeOrUniversity, GovernmentAgency = schema:GovernmentOrganization, Company = schema:Corporation, Person = schema:Person, Place = schema:Place, Webpage = schema:WebPage, Law = schema:Legislation, AcademicProgram = schema:EducationalOccupationalProgram, Project = schema:Project, Event = schema:Event |
| narrower (`rdfs:subClassOf`) | ours is a special case | Department, AdministrativeUnit, Committee, Association ⊑ schema:Organization; ResearchCenter ⊑ schema:ResearchOrganization; Building, Facility ⊑ schema:Place; VRTour, Document, Policy ⊑ schema:CreativeWork; VRPanorama ⊑ schema:ImageObject; Topic ⊑ schema:DefinedTerm |
| close match (`skos:closeMatch`) | similar, but schema.org models it differently | Role ~ schema:OrganizationRole (schema.org uses it as a wrapper around a property value); Room ~ schema:Room (schema.org puts Room under Accommodation, i.e. hotel rooms); FundingProgram ~ schema:FundingScheme (schema.org types it as an Organization) |
| new | no schema.org term | Professor and its 4 ranks (schema.org only has the `jobTitle` text), Researcher, Floor (schema.org only has `floorLevel`), VRTag and its 6 types, PolicyRule, Signage, Program, Meeting, AcademicEvent |

Properties: reused as equivalent: `hasMember` = schema:member, `affiliatedWith` = schema:affiliation,
`subOrganizationOf` = schema:parentOrganization, `containedInPlace` = schema:containedInPlace,
`locatedIn` = schema:location, `establishedBy` = schema:founder, `fundedBy` = schema:funder,
`mentions` = schema:mentions, `panoramaOf` = schema:contentLocation, `broader` = skos:broader,
`depicts` = Wikidata P180; narrower than schema.org: `memberOf`, `memberInstitutionOf` ⊑ schema:memberOf,
`hasTopic`, `talksAbout` ⊑ schema:about, `ruleOf`, `panoramaInTour` ⊑ schema:isPartOf.
**Newly added** (no schema.org equivalent): `directs`, `partnerOf`, `partnerCenterOf`, `leadsTo`, `hasTag`/`tagIn`,
`responsibleFor`, `reviews`, `approves`, `roleIn`, `governs`, `compliesWith`, `offersProgram`, `linkedProgram`,
`conductedBy`, `nextTo`.

**Not done, on purpose:** we do not link entities to Wikidata items (Q-numbers). None of the source files contains
them, and looking them up would add facts from outside `data/`. This is listed as future work.

## 7. Ontology-to-KG mapping

`mapping.csv` lists, for every source file, which raw field becomes which class, relation, data property or
instance, and whether the step is `extraction` or a hand-written `rule`. Summary:

| Source | Main classes filled | Main relations filled |
|---|---|---|
| floor_plan.csv (+ jpg, NOTE) | Building, Floor, Room, Facility, ResearchCenter, AdministrativeUnit, Company, Association, Signage | locatedIn, containedInPlace, mentions |
| tour.txt, tour_url.txt | VRTour, VRPanorama, 6 VRTag types, Place, Facility, Meeting, Topic | leadsTo, hasTag, talksAbout, depicts, panoramaOf, panoramaInTour, nextTo |
| twisc_ntust_members.txt | Person + Professor ranks, Researcher, ResearchCenter, Department, University | directs, memberOf, subOrganizationOf |
| tacc_about.txt, tacc_index.txt | ResearchCenter, GovernmentAgency, University, Project, FundingProgram, AcademicEvent, Webpage | establishedBy, memberInstitutionOf, conductedBy, fundedBy, hasTopic, linkedProgram, hasWebsite, mentions |
| twisc_home.txt | ResearchCenter, FundingProgram, GovernmentAgency, Project | partnerCenterOf, partnerOf, fundedBy, conductedBy |
| ntust_im_dept_home.txt | Department, AcademicProgram, Room, Floor, Building | offersProgram, locatedIn, containedInPlace |
| ntust_information_security_policy.txt | Policy, PolicyRule, Committee, AdministrativeUnit, Role, Law, Topic | ruleOf, governs, reviews, approves, roleIn, responsibleFor, compliesWith, hasTopic |

## 8. Modeling decisions that depend on gaps in the data

| Decision | Reason |
|---|---|
| **TWISC** (national center, founded 2005) and **TWISC@NTUST** are two entities, linked by `partnerCenterOf` | `twisc_home.txt` lists TWISC@NTUST as one of seven partner university centers. Merging them would give the NTUST center a 2005 founding year and a Nangang address that belong to the national center. |
| The plaque in VR room R3 is `R3 depicts TWISC_NTUST` (method extraction), not a tag | The plaque is part of the panorama, not an iStaging tag. The `tour.txt` header says the plaque means the center *at NTUST*. |
| VR rooms R3-R5 (lab entrance, lab, meeting room) have **no floor** and **no owning organization** | No source says which floor or which unit they belong to. They are only `containedInPlace IA_Building` (tour header). |
| NSC (National Science Council, funder of TWISC in 2005) and NSTC (launched TACC in 2023) are **not merged** | No source says they are the same body, so the merge would be an outside fact. |
| TACC is one entity with two locations (Heping E. Rd. address, IA Building 2F) | Same Chinese and English names in tacc_index.txt and floor_plan.csv. The relation between the two locations is not stated. |
| Floor-directory units are **not** linked to NTUST by `subOrganizationOf` | The sign does not say which units belong to the university (it includes a company and an alumni association). |
| The Information Security Committee and the Computer and Information Center **are** `subOrganizationOf NTUST`, method `rule` | They are named as roles inside NTUST's own policy. Marked as a rule, not an extraction. |
| Computer and Information Center `responsibleFor` policy rules 2, 10, 11, 12, 13 is a **manual mapping** (method `rule`) | The policy summary says the Center "handles technical controls, incident support, continuity plans, backups" and rule 10 says "report ... to the Center". Matching these phrases to rule numbers was done **by hand**; the source does not list rule numbers for the Center. |
| Floor-directory units are typed `ResearchCenter` or `AdministrativeUnit` by a **keyword rule** (method `rule`) | The sign gives only names. A unit is a `ResearchCenter` if its name contains "Research Center" / "Cybersecurity Center" (or it is TWISC@NTUST); every other unit is an `AdministrativeUnit`. This is our classification rule, **not something the data states**. E.g. "Center for IoT Innovation" may well do research. |
