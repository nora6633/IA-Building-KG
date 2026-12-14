# Rubric checklist

Status: **done** = evidence exists in the repo; **partial** = only part of it exists; **missing** = not done;
**team** = can only be done by the team (recording, presenting, names).

## 1. Problem definition, contributions, dataset (1.5)

| Item | Status | Evidence |
|---|---|---|
| Problem definition and knowledge discovery goal; explicit questions | done | slide 5; competency questions Q1-Q5 + spare in `ontology/ontology.md` §1 and `rag/questions.py` |
| 3-5 contributions, each specific and verifiable | done | slide 6 (5 contributions with numbers and file pointers) |
| Related work (data mining, ontology/KG, RAG/GraphRAG) | done | slide 5 table; references on slide 20 |
| Dataset: sources, cleaning, basic EDA, size statistics, known limitations | done | slide 7; README "Data and provenance"; `kg/gaps.log` (21 gaps); `kg/rejected_triples.log` |

## 2. Ontology and conceptual modeling (2.5)

| Item | Status | Evidence |
|---|---|---|
| Core classes and is-a hierarchy, with reasons | done | 45 classes, `ontology/ontology_hierarchy.png`, `ontology/ontology.md` §2-3 (design principles, classes); slide 7 |
| Relations with domain/range; data properties and types | done | 35 object + 21 data properties, tables in `ontology/ontology.md` §4; `ontology/ontology_relations.png`; slide 8 |
| At least 2 rules/constraints + one inferred fact | done | R1-R7, C1-C4; worked examples in `ontology/ontology.md` §5 and `ontology/reasoner.py` output; slide 8 (P02 affiliatedWith NTUST) |
| Reuse / alignment (schema.org, Wikidata, ...) | done | 11 equivalent, 12 subClassOf, 3 closeMatch; `ontology/ontology.ttl`; `ontology/ontology.md` §6 |
| Ontology diagram + ontology-to-KG mapping | done | `ontology/ontology_diagram.png`; `ontology/ontology.md` §7 + `ontology/mapping.csv` (78 rows, incl. MANUAL MAPPING / KEYWORD RULE labels); slide 8 example |

## 3. KG construction and GraphRAG (2.0)

| Item | Status | Evidence |
|---|---|---|
| End-to-end architecture diagram | done | `figures/architecture.png`; slides 12-13 |
| Ontology-guided extraction + entity resolution | done | `kg/build_kg.py`; `kg/alias_table.csv`; 12 merged entities; 14 rejected triples (`kg/rejected_triples.log`) |
| Graph storage and querying (class hierarchy / relations) | done | NetworkX `kg/kg.graphml` + OWL `ontology/ontology.ttl`; `kg/queries.md` (6 example queries + Q1-Q5 checks, all PASS) |
| Working GraphRAG, multi-hop, live demo | done (code) / team (live demo) | `rag/graphrag.py`; `rag/demo.py --q 3`, `--q 5` print the walked path; steps in `handover/demo_steps.md` |

## 4. Traditional RAG vs GraphRAG (1.0)

| Item | Status | Evidence |
|---|---|---|
| Same 5 questions, at least 2 multi-hop, side-by-side table, which is better | done | `rag/comparison.md` (Q1-Q5 + spare; Q3, Q5 multi-hop; evidence + answers side by side); slide 11 |
| Why each wins/loses; how ontology/graph helped | done | "Why" column and per-question sections in `rag/comparison.md`; Q4 honestly a tie; Q1 loose-match note |

## 5. Machine learning on the KG (1.0)

| Item | Status | Evidence |
|---|---|---|
| Working graph ML | done | degree, betweenness, Louvain in `graphml/analyze.py`; `graphml/centrality.csv`, `communities.csv`; `figures/graph_ml.png` |
| Insight at concept level; limitations and future work | done | `graphml/analysis.md` (3 insights, limitations, future work); slides 16-18 |

## 6. Presentation and communication (1.0)

| Item | Status | Evidence |
|---|---|---|
| Structure: problem → ontology → system → results; within time limit | done (slides) / team (timing) | `slides/slides.md` + `slides/Group8_William_IA-Building-KG.pdf` (20 slides, rubric order; the rubric suggests about 14, and each figure now has its own slide); time limit not given in the rubric - rehearse |
| Clear English, explains concepts, Q&A | team | simple-English speaker notes in `slides/slides.md` (HTML comments); `handover/qa.md` (10 Q&A, EN + ZH) |
| Live demo / walkthrough | team | `handover/demo_steps.md` |

## 7. Short video (1.0)

| Item | Status | Evidence |
|---|---|---|
| Follows suggested structure | done (script) | `video/script.md` (15 s / 75 s / 50 s / 100 s / 15 s = 4 min 15 s) |
| Visual/editing quality, subtitles | team | script lines can be used as subtitles |
| Shows ontology, KG, a GraphRAG query, a graph ML result | done (script) / team (recording) | `video/script.md` part 4 + demo checklist |
| The `.mp4` file itself | **missing (team)** | record, 3-5 min, < 100 MB |

## Submission

| Item | Status | Note |
|---|---|---|
| `Group8_William_IA-Building-KG.pdf` | done | `slides/Group8_William_IA-Building-KG.pdf`; team data filled in (Group 8) |
| `Group8_William_IA-Building-KG.mp4` | missing (team) | planned name only; video not recorded yet - see `video/script.md` |
| Group ID, leader name, member names, student IDs | done | slides 1 and 4, `video/script.md`, README, `handover/brief.md` |
| Embedded demo video on slide 19 | missing (team) | slide 19 lists what the demo shows; the video is not recorded or embedded yet |

## Bonus (optional)

| Item | Status | Note |
|---|---|---|
| Public GitHub repo with README | done | https://github.com/nora6633/IA-Building-KG (link on slides 1 and 4 and in README) |
| Built on VR Maker (tour objects linked to the KG / VR front end) | partial | the tour was made by our team with iStaging VR Maker and is *modeled in* the KG (rooms, tags, hotspots); the tour itself does not link to the KG and is not a Q&A front end |
| OWL/RDF ontology with a reasoner | partial | OWL Turtle file + owlrl (OWL 2 RL) cross-check; not opened in Protégé |
| Reproducible pipeline | done | `run_all.py`, pinned `requirements.txt`, clean-run check |
| Quantitative evaluation (faithfulness, Hits@k, MRR) | missing | only a loose key-fact string check |
| KG visualization / explainability | done | `figures/tour_graph.png`, `figures/graph_ml.png`; GraphRAG prints paths and cites a source for every triple |
