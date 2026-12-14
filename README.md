# From the IA Building Directory to a Cybersecurity Knowledge Graph: Ontology + GraphRAG for NTUST's TWISC

Final project for *Data Mining and Knowledge Discovery* (EMI). We model the cybersecurity units of the NTUST IA
Building (the floor directory sign, a VR tour, web pages and the NTUST Information Security Policy) with an
**ontology**, build a **knowledge graph where every triple cites its source**, answer 5 competency questions with
**GraphRAG** and compare it with **traditional RAG**, and run **graph ML** (centrality, Louvain communities).

Everything runs **offline with Python libraries only**. No paid API is needed.

**Group 8** - leader 朱維鴻（M11409320）; members 蔣馥安（M11409315）, 盧綺音（M11509318）.
GitHub: https://github.com/nora6633/IA-Building-KG

Submission files: `slides/Group8_William_IA-Building-KG.pdf` (slides) and `Group8_William_IA-Building-KG.mp4` (video, **not recorded yet**).

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # pinned versions, tested with Python 3.9.6 on macOS
.venv/bin/python run_all.py                      # whole pipeline, about 1 minute
.venv/bin/python rag/demo.py --q 5               # one question: RAG vs GraphRAG side by side, with the graph path
.venv/bin/python rag/demo.py "Who directs TWISC@NTUST?"   # any question in English
.venv/bin/python rag/demo.py --list              # the evaluation questions
```

Slides PDF (needs Node.js and Google Chrome; not part of `run_all.py`):

```bash
cd slides && npx -y @marp-team/marp-cli@latest slides.md --pdf --allow-local-files -o Group8_William_IA-Building-KG.pdf
# if Marp hangs, point it to Chrome: CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" npx ...
.venv/bin/python slides/export_notes.py           # copy the speaker notes to slides/speaker_notes.md
```

## What `run_all.py` does

| Phase | Script | Output |
|---|---|---|
| 1 Ontology | `ontology/build_ontology.py` | `ontology/ontology.ttl` (OWL, Turtle), `ontology.json`, tables in `ontology.md` |
| 1 | `ontology/draw_ontology.py` | `ontology/ontology_diagram.png`, `_hierarchy.png`, `_relations.png` |
| 1 | `ontology/reasoner.py` | worked rule examples, constraint tests, owlrl cross-check |
| 2 KG | `kg/build_kg.py` | `kg/kg.graphml`, `triples.csv`, `nodes.csv`, `alias_table.csv`, `rejected_triples.log`, `gaps.log` |
| 2 | `kg/queries.py` | `kg/queries.md`: example queries + automatic checks of the Q1-Q5 answers |
| 2 | `kg/draw_tour.py` | `figures/tour_graph.png`, `kg/assignment1_check.md` |
| 3 RAG | `rag/compare.py` | `rag/comparison.md` (+ `.json`): same 6 questions, both methods side by side |
| 4 Graph ML | `graphml/analyze.py` | `graphml/analysis.md`, `centrality.csv`, `communities.csv`, `figures/graph_ml.png` |
| 5 | `figures/draw_architecture.py` | `figures/architecture.png` (pipeline diagram) |

Other folders: `slides/` (slides.md + Group8_William_IA-Building-KG.pdf + speaker_notes.md), `video/script.md`, `handover/` (notes for the presenter),
`CHECKLIST.md` (rubric coverage).

## Data (`data/`) and provenance

| File | Content | Origin |
|---|---|---|
| `floor_plan.csv`, `floor_plan_NOTE.txt` | IA Building floor directory sign: 23 rows, B1-11F | transcribed from the sign photo (`floor_plan.jpg`) |
| `tour.txt`, `tour_url.txt` | VR tour: 5 panoramas (R1-R5), 6 tags (T1-T6), 10 hotspots | our VR tour, made with iStaging VR Maker (below) |
| `sources/twisc_ntust_members.txt` | 14 members of TWISC@NTUST | twisc-official.prlab.io (members page) |
| `sources/tacc_index.txt`, `tacc_about.txt` | Taiwan Academic Cybersecurity Center: teams, projects, news | www.tacc.tw/Index, /about |
| `sources/twisc_home.txt` | national TWISC | www.twisc.org/tw/ |
| `sources/ntust_im_dept_home.txt` | Department of Information Management | header URL is www.cs.ntust.edu.tw (see note) |
| `sources/ntust_information_security_policy.txt` | NTUST Information Security Policy: roles, 14 rules | NTUST PDF (URL in the file header) |

* **The six files in `data/sources/` are AI-made summaries of the web pages / PDF (read 2026-12-14), not verbatim
  copies.** They are the only facts the KG is allowed to use; nothing is added from outside knowledge.
* The URL in `ntust_im_dept_home.txt` points to the CSIE site but the content is about the IM department; we follow
  the content and keep this as a note.
* `data/assignment1_answers_draft.md` is not used as domain data. The course rubric is kept locally and is not
  part of this repository; no code reads it.
* **VR tour credit:** the VR tour was made by our team members with **iStaging VR Maker** and is hosted on iStaging LiveTour:
  <https://livetour.istaging.com/9369e4ab-f11a-40d5-a7d4-9ddd2ae29cc9> (from `data/tour_url.txt`).

**Provenance in the KG.** Every row of `kg/triples.csv` has `source` (file name) and `method`:

* `extraction` (612): written in a source file;
* `rule` (217): created by one of our mapping rules (e.g. unit type by keyword), with a note;
* `inferred` (144): derived by the reasoner; the `rule` column names the rule (R1-R6), and `source` lists the
  premise files.

## Ontology

45 classes under 12 disjoint top classes (Person, Organization, Role, Place, VRTour, VRPanorama, VRTag, Document,
Program, Project, Topic, Event); 35 object properties with domain/range, 21 data properties; rules R1-R7
(transitive, inverse, property chains, sub-property, symmetric, subclass) and constraints C1-C4 (disjointness,
"a tag is in exactly one room", closed-world domain/range check, tag type). 26 classes reuse schema.org, SKOS or
Wikidata (11 equivalent, 12 subClassOf, 3 closeMatch). Design reasons, competency questions and every change from the
suggested design: `ontology/ontology.md`. Raw field → class/relation mapping: `ontology/mapping.csv` (78 rows).

## Results in one paragraph

GraphRAG answers all 6 questions (Q1-Q5 + spare) and prints the path it walked; TF-IDF RAG ties on Q4 (the answer is
one sentence of one document) and fails the questions that need joins across files, counting or paths
(`rag/comparison.md`). Graph ML: 7 stable Louvain communities (Q = 0.70); about 42% / 40% of the shortest paths from
VR nodes to organizations pass through the floor directory sign / the TWISC@NTUST plaque (approximate share of
shortest paths) (`graphml/analysis.md`).

## Limitations

### Data
* All files in `data/sources/` are **AI-made summaries** of web pages and of the NTUST Information Security Policy,
  not verbatim copies. They are the only facts the KG is allowed to use.
* No research interests, expertise, labs or publications are given for any person; persons have only Chinese names
  (no romanization is generated) and an ID (P01-P14).
* The VR rooms R3-R5 (lab entrance, lab, meeting room) have no floor and no owning organization in the data.
* See `kg/gaps.log` for the full list of things the sources do not say (21 items).

### Facts that are inferred or rule-based, not written in the sources
* **`Project fundedBy TACC` is inferred (method = `rule`), the data does not directly name the funder.**
  `tacc_index.txt` lists the projects as "TACC integrated project teams", and `tacc_about.txt` says institutions are
  "funded for integrated projects", but no source says *who* pays for each project. The 5 `fundedBy TACC`
  triples carry this note in `kg/triples.csv`.
* `Computer and Information Center responsibleFor` policy rules 2, 10, 11, 12, 13 is a **manual mapping** from the
  role text to rule numbers (method = `rule`, note `MANUAL MAPPING`).
* Floor-directory units are typed `ResearchCenter` / `AdministrativeUnit` by a **keyword rule** on their names,
  not by anything the data states.
* Topics are assigned with a keyword dictionary (method = `rule`), and every topic is placed under `Cybersecurity`.
* University abbreviations (NCKU, NTU, ...) are matched to full names through a hand-written alias table
  (entity resolution only; it adds no facts). NTHU appears only as an abbreviation.

### Methods
* **The LLM answer step (`rag/llm.py`) is optional and untested.** It runs only if `ANTHROPIC_API_KEY` is set and
  the `anthropic` package is installed; it was never run for this project. All reported results (`rag/comparison.md`)
  come from the offline pipeline without any LLM, and the slides/video do not claim that an LLM was used.
* GraphRAG answers through 6 question patterns (who-directs, count-members, project-chain, policy-roles, tour-path,
  floor) parameterized by the linked entities; other questions fall back to listing the most relevant triples. It
  says so when the KG has no fact, instead of guessing.
* Traditional RAG results depend on its settings: with 2 extracted sentences instead of 3, it misses the
  Computer and Information Center sentence in Q4. The key-fact check is a loose string match (Q1 scores 1/3 only
  because "NTUST" appears inside "TWISC@NTUST").
* The comparison uses 6 hand-written questions on a small KG: it shows *kinds* of questions each method handles,
  not a general accuracy number.
* Graph ML runs on a small graph (170 nodes, 253 asserted edges), undirected and unweighted; communities mostly
  follow the source files; no node embeddings.

## Requirements

Pinned in `requirements.txt`: networkx 3.2.1, scikit-learn 1.6.1, pandas 2.3.3, matplotlib 3.9.4, rdflib 7.6.0,
owlrl 7.6.2, numpy 2.0.2. Graphviz is not needed (all diagrams use matplotlib).
