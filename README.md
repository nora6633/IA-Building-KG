[English](README.md) | [繁體中文](README.zh-TW.md)

# From the IA Building Directory to a Cybersecurity Knowledge Graph: Ontology + GraphRAG for NTUST's TWISC

We took what we could find about the cybersecurity units in NTUST's IA Building and turned it into a knowledge
graph. The sources were a floor directory sign, a VR tour we made, a few web pages and the university's
information security policy. The facts are spread across these files, so a question like "which VR room shows
the document about backups, and how many clicks away is it?" needs several of them at once. A graph lets us answer that.

This is our final project for *Data Mining and Knowledge Discovery* (EMI). We design an ontology, build a knowledge
graph where every triple cites its source file, answer 5 questions with GraphRAG, compare it with traditional RAG,
and run graph ML (centrality and Louvain communities). Everything runs offline with Python libraries; no paid API
is needed.

Parts of the code and the documents were written with help from AI tools. We checked the results ourselves.

**Group 8**: leader 朱維鴻（M11409320）; members 蔣馥安（M11409315）, 盧綺音（M11509318）.
GitHub: https://github.com/nora6633/IA-Building-KG

Submission files: `slides/Group8_William_IA-Building-KG.pdf` (slides) and `Group8_William_IA-Building-KG.mp4`
(video, **not recorded yet**).

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt        # pinned versions, tested with Python 3.9.6 on macOS
.venv/bin/python run_all.py                      # whole pipeline, about 1 minute
.venv/bin/python rag/demo.py --q 5               # one question: RAG vs GraphRAG side by side, with the graph path
.venv/bin/python rag/demo.py "Who directs TWISC@NTUST?"   # any question in English
.venv/bin/python rag/demo.py --list              # the evaluation questions
```

`run_all.py` gives the same output files every time you run it: sets are sorted, blank nodes in the ontology get
fixed ids, and the hash seed and the Louvain seed are fixed.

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
| 4 Graph ML | `graphml/analyze.py` | `graphml/analysis.md`, `centrality.csv`, `communities.csv`, `figures/graph_ml.png` (+ `graph_ml_network.png`, `graph_ml_top10.png` for the slides) |
| 5 | `figures/draw_architecture.py` | `figures/architecture.png` (pipeline diagram) |

Other folders: `slides/` (slides.md, Group8_William_IA-Building-KG.pdf, speaker_notes.md), `video/script.md`,
`handover/` (notes for the presenter), and `CHECKLIST.md` (how we cover the rubric).

## Data (`data/`) and where it comes from

| File | Content | Origin |
|---|---|---|
| `floor_plan.csv`, `floor_plan_NOTE.txt` | IA Building floor directory sign: 23 rows, B1-11F | transcribed from the sign photo (`floor_plan.jpg`) |
| `tour.txt`, `tour_url.txt` | VR tour: 5 panoramas (R1-R5), 6 tags (T1-T6), 10 hotspots | our VR tour, made with iStaging VR Maker (below) |
| `sources/twisc_ntust_members.txt` | 14 members of TWISC@NTUST | twisc-official.prlab.io (members page) |
| `sources/tacc_index.txt`, `tacc_about.txt` | Taiwan Academic Cybersecurity Center: teams, projects, news | www.tacc.tw/Index, /about |
| `sources/twisc_home.txt` | national TWISC | www.twisc.org/tw/ |
| `sources/ntust_im_dept_home.txt` | Department of Information Management | header URL is www.cs.ntust.edu.tw (see note) |
| `sources/ntust_information_security_policy.txt` | NTUST Information Security Policy: roles, 14 rules | NTUST PDF (URL in the file header) |

The six files in `data/sources/` are **AI-made summaries** of the web pages and the PDF (read on 2026-12-14), not
exact copies. They are the only facts the KG may use. We add nothing from outside knowledge.

A few notes:

* The URL in `ntust_im_dept_home.txt` points to the CSIE site, but the content is about the IM department. We go by
  the content and keep this as a note.
* `data/assignment1_answers_draft.md` is not used as domain data. The course rubric stays on our computers and is
  not in this repository; no code reads it.
* **VR tour credit:** our team members made the VR tour with **iStaging VR Maker**. It is hosted on iStaging LiveTour:
  <https://livetour.istaging.com/9369e4ab-f11a-40d5-a7d4-9ddd2ae29cc9> (from `data/tour_url.txt`).

Every row of `kg/triples.csv` has a `source` (file name) and a `method`:

* `extraction` (612): written in a source file.
* `rule` (217): made by one of our mapping rules (for example, unit type by keyword), with a note.
* `inferred` (144): added by the reasoner. The `rule` column names the rule (R1-R6), and `source` lists the files the
  premises came from.

## Ontology

There are 45 classes under 12 disjoint top classes (Person, Organization, Role, Place, VRTour, VRPanorama, VRTag,
Document, Program, Project, Topic, Event), 35 object properties with domain and range, and 21 data properties.
Rules R1-R7 cover transitive, inverse, property chains, sub-property, symmetric and subclass. Constraints C1-C4
cover disjointness, "a tag is in exactly one room", a closed-world domain/range check, and tag type.
26 classes reuse schema.org, SKOS or Wikidata (11 equivalent, 12 subClassOf, 3 closeMatch).

Why we designed it this way, the competency questions, and every change from the suggested design are in
`ontology/ontology.md`. The mapping from raw fields to classes and relations is in `ontology/mapping.csv` (78 rows).

## Results

GraphRAG answers all 6 questions (Q1-Q5 plus a spare) and prints the path it walked. TF-IDF RAG ties on Q4, where
the answer is one sentence of one document. It fails the questions that need facts from several files, counting
or a path (`rag/comparison.md`).

For graph ML, Louvain finds 7 stable communities (Q = 0.70). About 42% of the shortest paths from VR nodes to
organizations pass through the floor directory sign, and about 40% through the TWISC@NTUST plaque (approximate share
of shortest paths; `graphml/analysis.md`).

## Limitations

**The data.**

* All files in `data/sources/` are **AI-made summaries** of web pages and of the NTUST Information Security Policy,
  not exact copies. They are the only facts the KG may use.
* No person has research interests, expertise, labs or publications in the data. Persons have only Chinese names
  (we don't generate romanizations) and an ID (P01-P14).
* The VR rooms R3-R5 (lab entrance, lab, meeting room) have no floor and no owning organization in the data.
* `kg/gaps.log` lists all 21 things the sources don't say.

**Facts that come from our rules or the reasoner, not from the sources.**

* **`Project fundedBy TACC` comes from our rule (method = `rule`); the data does not name the funder.**
  `tacc_index.txt` lists the projects as "TACC integrated project teams", and `tacc_about.txt` says institutions are
  "funded for integrated projects", but no source says *who* pays for each project. The 5 `fundedBy TACC` triples
  carry this note in `kg/triples.csv`.
* `Computer and Information Center responsibleFor` policy rules 2, 10, 11, 12, 13 is a **manual mapping** from the
  role text to rule numbers (method = `rule`, note `MANUAL MAPPING`).
* Units on the floor directory are typed `ResearchCenter` or `AdministrativeUnit` by a **keyword rule** on their
  names. The data doesn't state their type.
* Topics come from a keyword dictionary (method = `rule`), and every topic is placed under `Cybersecurity`.
* University abbreviations (NCKU, NTU, ...) are matched to full names with a hand-written alias table. This only
  merges names and adds no facts. NTHU appears only as an abbreviation.

**The methods.**

* **The LLM answer step (`rag/llm.py`) is optional and untested.** It runs only if `ANTHROPIC_API_KEY` is set and the
  `anthropic` package is installed, and we never ran it. All reported results (`rag/comparison.md`) come from the
  offline pipeline without any LLM, and the slides and video don't claim an LLM was used.
* GraphRAG answers through 6 question patterns (who-directs, count-members, project-chain, policy-roles, tour-path,
  floor), filled in with the linked entities. Other questions fall back to a list of the most relevant triples.
  When the KG has no fact, it says so instead of guessing.
* Traditional RAG depends on its settings. With 2 extracted sentences instead of 3, it misses the Computer and
  Information Center sentence in Q4. The key-fact check is a loose string match: Q1 gets 1/3 only because "NTUST"
  appears inside "TWISC@NTUST".
* The comparison uses 6 hand-written questions on a small KG. It shows which *kinds* of questions each method can
  handle. It is not a general accuracy number.
* Graph ML runs on a small graph (170 nodes, 253 asserted edges), undirected and unweighted. The communities mostly
  follow the source files, and we use no node embeddings.

## Requirements

Pinned in `requirements.txt`: networkx 3.2.1, scikit-learn 1.6.1, pandas 2.3.3, matplotlib 3.9.4, rdflib 7.6.0,
owlrl 7.6.2, numpy 2.0.2. Graphviz is not needed; all diagrams use matplotlib.
