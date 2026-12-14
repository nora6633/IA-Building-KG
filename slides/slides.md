---
marp: true
theme: default
paginate: true
size: 16:9
title: From the IA Building Directory to a Cybersecurity Knowledge Graph
style: |
  section { font-size: 24px; padding: 40px 56px; color: #1f1f1f; }
  h1 { font-size: 40px; color: #1f1f1f; }
  h2 { font-size: 32px; color: #257de0; margin-bottom: 12px; }
  table { font-size: 18px; }
  .small { font-size: 17px; color: #5f5f5f; }
  .tag-ext { color: #257de0; font-weight: bold; }
  .tag-inf { color: #f47230; font-weight: bold; }
  .tag-rule { color: #6a4ce2; font-weight: bold; }
  img[alt~="center"] { display: block; margin: 0 auto; }
  section.tight { font-size: 19px; padding-top: 28px; }
  section.tight h2 { margin-bottom: 4px; }
  section.tight ul { margin-top: 4px; }
---

<!-- _paginate: false -->

# From the IA Building Directory to a Cybersecurity Knowledge Graph

## Ontology + GraphRAG for NTUST's TWISC

Data Mining and Knowledge Discovery (EMI) - Final Project

**Group 8** - 朱維鴻（M11409320）、蔣馥安（M11409315）、盧綺音（M11509318） - December 2026

Code: https://github.com/nora6633/IA-Building-KG

![w:640 center](../figures/tour_graph.png)

<!--
Hello everyone. Our project is called "From the IA Building Directory to a Cybersecurity Knowledge Graph".
We start from a real thing: the floor directory sign in the IA Building at NTUST, and a VR tour of the building.
We connect it to the cybersecurity research center on the second floor, TWISC at NTUST.
We build an ontology, a knowledge graph, a GraphRAG question answering system, and we run graph machine learning on it.
The picture shows the VR tour as a graph: five panoramas and six tags.
-->

---

## Outline

1. Team
2. Problem and related work
3. Contributions
4. Dataset
5. Ontology design (2 slides)
6. System: KG construction and GraphRAG (2 slides)
7. Traditional RAG vs GraphRAG
8. Graph ML and the knowledge we discovered
9. Demo video
10. References

<!--
This is our outline. First the problem and our contributions.
Then the data, the ontology, and the system.
Then we compare traditional RAG with GraphRAG, show graph machine learning, a demo video, and references.
-->

---

## Team

| Role | Name (Student ID) |
|---|---|
| Leader | 朱維鴻（M11409320） |
| Member | 蔣馥安（M11409315） |
| Member | 盧綺音（M11509318） |

**Group ID:** Group 8
**Code:** `python run_all.py` runs everything offline - GitHub: https://github.com/nora6633/IA-Building-KG

<!--
We are Group 8. Our leader is 朱維鴻. Our members are 蔣馥安 and 盧綺音.
All our code runs with one command, python run_all.py, and it does not need any paid API.
-->

---

## Problem and related work

**Problem.** Facts about the IA Building's cybersecurity units are spread over a floor sign, a VR tour, web pages and a policy PDF. A visitor cannot ask *multi-hop* questions such as "which VR room shows the document about backups, and how far is it from the entrance?"

**Goal.** Model the domain (ontology), build a KG with **provenance on every fact**, answer 5 competency questions, and discover structure with graph ML.

| Approach | What it does | Gap we address |
|---|---|---|
| Traditional RAG (Lewis et al., 2020) | vector search over text chunks | cannot join facts across files or count |
| GraphRAG (Edge et al., 2024) | LLM builds a graph from text | our graph is **ontology-guided** and every triple cites its source; no LLM needed |
| KGs and ontologies (Hogan et al., 2021; schema.org; Wikidata) | shared vocabularies | we **reuse** them and add a small domain layer |

<!--
Here is the problem. The information about the cybersecurity units in the IA Building is in many places:
a floor sign, a VR tour, some web pages, and a security policy PDF.
A visitor cannot easily ask questions that need several steps, like:
"Which VR room shows the document about backups, and how many clicks is it from the entrance?"
Our goal is to model this domain with an ontology, build a knowledge graph where every fact says where it came from,
and answer five questions.
Compared with related work: normal RAG only searches text. Microsoft's GraphRAG uses an LLM to build the graph.
Our graph is guided by an ontology, and every fact has a source file. We reuse schema.org and Wikidata.
-->

---

## Contributions

1. **Ontology:** 45 classes, 35 object + 21 data properties, 8 inference rules + 4 constraints; 26 of 45 classes aligned to schema.org / SKOS / Wikidata; OWL file cross-checked with the owlrl reasoner. → `ontology/ontology.ttl`, `ontology/ontology.md`
2. **Ontology-guided KG:** 170 entities, 973 triples, **every triple with source + method** (612 extracted / 217 rule-based / 144 inferred); 12 entities merged across files; 14 triples rejected by domain/range checks. → `kg/triples.csv`, `kg/rejected_triples.log`
3. **GraphRAG vs traditional RAG:** same 5 questions + 1 spare, 2 multi-hop; GraphRAG answers all 6 with the walked path; TF-IDF RAG ties only on Q4. → `rag/comparison.md`, `rag/demo.py`
4. **Graph ML:** degree, betweenness, Louvain (7 stable communities, Q = 0.70); found that the floor directory sign bridges the VR tour and the organizations. → `graphml/analysis.md`
5. **VR tour in the KG:** our own iStaging VR Maker tour (5 panoramas, 6 tags, 10 hotspots) is part of the graph, so tour questions (rooms, clicks) are graph queries. → `kg/draw_tour.py`

<!--
We have five contributions. Each one has numbers and a file you can check.
One: an ontology with 45 classes, 35 relations and 21 data properties, 8 inference rules and 4 constraints.
26 classes reuse schema.org, SKOS or Wikidata. We export it as OWL and check it with a standard reasoner.
Two: a knowledge graph with 170 entities and 973 triples. Every triple says its source file and its method:
extracted from the text, made by a rule, or inferred by the reasoner. The ontology rejected 14 wrong triples.
Three: we compare traditional RAG and GraphRAG on the same questions. GraphRAG answers all six. RAG only ties on one.
Four: graph machine learning finds a bridge between the VR tour and the organizations.
Five: the VR tour itself is inside the graph, so we can ask about rooms and clicks.
-->

---

## Dataset

| File (data/) | Content | Words | Triples from it |
|---|---|---|---|
| `floor_plan.csv` + NOTE | IA Building floor sign, 23 rows, 11 floor groups (B1-11F) | 123 | 222 |
| `tour.txt` + `tour_url.txt` | VR tour: 5 panoramas, 6 tags, 10 hotspots | 493 | 149 |
| `ntust_information_security_policy.txt` | NTUST policy PDF, 14 rules, roles | 263 | 184 |
| `twisc_ntust_members.txt` | 14 members of TWISC@NTUST | 186 | 157 |
| `tacc_index.txt`, `tacc_about.txt` | TACC: teams, projects, news | 458 | 161 |
| `twisc_home.txt`, `ntust_im_dept_home.txt` | national TWISC, IM department | 283 | 100 |

**Preprocessing:** rule-based extraction per file, name normalization, an alias table for entity resolution (296 alias rows). **Known limits:** the 6 web/PDF files are **AI-made summaries**, not verbatim pages; no research interests for any person; VR rooms R3-R5 have no floor in the data (21 gaps logged in `kg/gaps.log`).

<p class="small">A triple may cite 2 files (inferred facts), so the column sums to more than 973.</p>

<!--
This is our data. It is small but real.
The floor sign has 23 rows. The VR tour has 5 panoramas, 6 tags and 10 hotspots.
We also use a security policy PDF and four web pages about TACC, TWISC, the IM department and the TWISC members.
Important: the web and PDF files are summaries made by an AI tool, not exact copies of the pages.
We only use facts that are in these files. When the data does not say something, we write it in a gaps log.
For example, no person has research interests in the data, and the lab rooms in the tour have no floor.
-->

---

<!-- _class: tight -->

## Ontology (1/2): classes and reuse

![w:900 center](../ontology/ontology_diagram.png)

<p class="small">12 top classes (Person, Organization, Role, Place, VRTour, VRPanorama, VRTag, Document, Program, Project, Topic, Event), declared disjoint. Reuse: 11 equivalent + 12 subClassOf + 3 closeMatch to schema.org / SKOS / Wikidata; 19 new classes (e.g. VRTag subtypes, PolicyRule, ResearchCenter). Example: DistinguishedProfessor ⊑ FullProfessor ⊑ Professor ⊑ Person.</p>

<!--
This is the ontology: the abstract model, before any data.
We have 12 top classes, like Person, Organization, Place, VR panorama, VR tag, Document and Topic.
They are disjoint: a thing cannot be both a person and a place.
We reuse existing vocabularies. 26 classes match schema.org, SKOS or Wikidata. For example, our Place is schema.org Place.
We add 19 new classes for our domain, for example the VR tag types and PolicyRule.
The hierarchy matters: a distinguished professor is a full professor, which is a professor, which is a person.
So when we ask for all professors, we also get the distinguished professor.
-->

---

## Ontology (2/2): relations, rules, mapping

| Rule | Type | Example of a NEW fact <span class="tag-inf">(inferred)</span> |
|---|---|---|
| R1 | transitive `containedInPlace` | Teachers' Office @10F in 10F + 10F in IA Building ⇒ office **in IA Building** |
| R2 | inverse `memberOf` ⇔ `hasMember` | P02 memberOf DeptIM ⇒ **DeptIM hasMember P02** |
| R3 | chain `memberOf` ∘ `subOrganizationOf` ⇒ `affiliatedWith` | P02 memberOf DeptIM + DeptIM subOrgOf NTUST ⇒ **P02 affiliatedWith NTUST** |
| C2 / C3 | cardinality / domain-range | a VR tag is in exactly 1 room; `memberOf` must start at a Person → 14 triples rejected |

**Relations** have domain and range, e.g. `directs: Person → ResearchCenter`, `talksAbout: VRTag → Organization ∪ Document ∪ Topic ∪ Place ∪ Event`, `leadsTo: VRPanorama → VRPanorama`.
**Mapping** (`ontology/mapping.csv`, 78 rows): `floor_plan.csv` row (2F, 臺灣資安科技研究中心) → ResearchCenter **TACC** <span class="tag-rule">(keyword rule)</span> `locatedIn` Floor **IA_2F** <span class="tag-ext">(extracted)</span>.

<p class="small">Labels used everywhere: <span class="tag-ext">extracted</span> = written in a source; <span class="tag-rule">rule</span> = our mapping rule (e.g. unit types by keyword; CIC ↔ policy rule numbers is a MANUAL MAPPING); <span class="tag-inf">inferred</span> = derived by the reasoner.</p>

<!--
Relations connect classes. Each relation has a domain and a range.
For example, "directs" goes from a Person to a Research Center.
We have 8 inference rules. Three examples:
R1 is transitive: if an office is on the 10th floor, and the 10th floor is in the IA Building, then the office is in the IA Building.
R2 is inverse: if a professor is a member of a department, the department has that professor as a member.
R3 is a chain: member of the IM department, plus the IM department is part of NTUST, gives: affiliated with NTUST. No text says this directly. The reasoner adds it.
We also have constraints. Our checker rejected 14 triples that broke domain or range rules, and wrote them in a log.
At the bottom, you see how one row of the floor sign becomes a research center on the second floor.
Every fact is labeled: extracted, rule-based, or inferred.
-->

---

## System (1/2): ontology-guided KG construction

![w:1060 center](../figures/architecture.png)

<p class="small">Storage and queries: NetworkX MultiDiGraph (kg.graphml) + OWL/Turtle (ontology.ttl). Example query using the hierarchy: <code>instances('Professor')</code> → 13 persons (7 Full, 1 Distinguished, 2 Associate, 3 Assistant). Every inferred triple stores its rule and premise sources.</p>

<!--
This is our whole pipeline. It runs with one command.
Step one, the data files. Step two, the ontology. Step three, extraction guided by the ontology:
each extractor reads one file, finds entities, and merges names that mean the same thing with an alias table.
Before a triple goes into the graph, we check it against the ontology. Wrong triples go to a log.
Step four, the reasoner adds new facts with the rules. Step five, the knowledge graph, stored with NetworkX.
On the right, three things use the graph: queries, GraphRAG, and graph machine learning.
Traditional RAG uses the same data files, so the comparison is fair.
-->

---

## System (2/2): GraphRAG with multi-hop reasoning

**Q5:** *Which VR tour room has a tag for the document that assigns backups to a university unit, and how many clicks from the entrance?*

1. **Entity linking**: "backups" → `Topic_Backup` (alias table + fuzzy match); class words → VRPanorama, VRTag, Document
2. **Relation choice** from the ontology: hasTopic, ruleOf, responsibleFor, talksAbout, tagIn, leadsTo
3. **Retrieval**: 4-hop subgraph (50 nodes, 56 edges)
4. **Path walked**:
   `Topic_Backup ←hasTopic− ISP_Rule13 −ruleOf→ NTUST_ISP`, `CIC −responsibleFor→ ISP_Rule13`
   `R5 −hasTag→ T5 −talksAbout→ NTUST_ISP`
   `R1 −leadsTo→ R2 −leadsTo→ R3 −leadsTo→ R5` (shortest path)
5. **Answer**: *R5 Meeting room, PDF tag T5, 3 clicks: R1 → R2 → R3 → R5* - each triple cited with its source file

<!--
Here is how GraphRAG answers a multi-hop question. Question five asks which VR room has a tag for the document about backups,
and how many clicks it takes from the entrance.
Step one: we find the entities in the question. The word "backups" links to the topic Backup.
Step two: the ontology tells us which relations to follow.
Step three: we take a small subgraph around the entities.
Step four: we walk the path. Backup is the topic of rule 13. Rule 13 is part of the security policy.
The PDF tag T5 talks about that policy, and T5 is in room R5. Then a shortest path from the entrance R1 to R5.
Step five: the answer is room R5, three clicks. Every step cites its source file.
We will show this live in the demo.
-->

---

## Traditional RAG vs GraphRAG (same questions)

| # | Question (short) | Traditional RAG (TF-IDF, top-3 chunks) | GraphRAG | Better |
|---|---|---|---|---|
| Q1 | Director + dept + university | lines about members, **no director name** ¹ | 查士朝, IM dept, NTUST (R3) | GraphRAG |
| Q2 | Members in IM / CSIE | copies 3 CSIE lines, cannot count | **IM 8, CSIE 5**, 1 no dept | GraphRAG |
| Q3 | TACC team dept → TWISC members **(multi-hop)** | right chunks, cannot join | **IM dept, 8 members** | GraphRAG |
| Q4 | Who supports backups / approves policy | **CIC + President, original wording** | CIC (rules 2, 13), President | **Tie** |
| Q5 | VR room with backup document, clicks **(multi-hop)** | tour header, no room | **R5, 3 clicks** | GraphRAG |
| Spare | Floor of TWISC@NTUST + neighbour | wrong lines | **2F, shares with TACC** | GraphRAG |

**Why:** GraphRAG wins when the answer needs joins across files, counting or paths; the ontology gives the relations to follow and entity resolution links the files. RAG is as good when the answer is **one sentence in one document** (Q4).
<p class="small">¹ Q1's 1/3 key-fact score for RAG is a loose string match ("NTUST" inside "TWISC@NTUST"); the answer contains no director name. Full table with evidence and paths: rag/comparison.md.</p>

<!--
We asked the same questions to both systems.
Traditional RAG uses TF-IDF vector search over 58 text chunks and copies the best sentences.
GraphRAG uses our knowledge graph.
GraphRAG is better on five questions. These questions need joins across files, counting, or paths.
For example, question two needs counting: 8 members in IM, 5 in computer science. RAG finds the right list but cannot count.
Questions three and five are multi-hop. RAG finds some correct text, but it cannot connect the facts.
Question four is a tie, and we want to be honest about it. The answer is written in one sentence of one document,
so text search finds it well, and it keeps the original wording.
-->

---

<!-- _class: tight -->

## Graph ML: what we discovered

![w:640 center](../figures/graph_ml.png)

- **Bridge:** the VR tour reaches organizations through photographed signs: about **42%** of VR→organization shortest paths pass through the **floor directory** and about **40%** through the **TWISC@NTUST plaque** (approximate share of shortest paths).
- **Broker:** TACC has the highest betweenness (0.435), above the most connected node.
- **Communities:** Louvain finds 7 stable communities (Q = 0.70) that mostly follow the source files; cross-file links come from entity resolution.

<p class="small">Limits: small graph (170 nodes, 253 asserted edges); no research-area data; undirected, unweighted.</p>

<!--
Now graph machine learning. We used degree centrality, betweenness centrality, and Louvain community detection.
Our main insight: the VR tour connects to the organizations through two photographed signs, not through the tags.
About 42 percent of the shortest paths from VR nodes to organizations pass through the floor directory sign,
and about 40 percent pass through the TWISC plaque. These are approximate shares of shortest paths.
This matches our title: the building directory is really the bridge.
Second, TACC has the highest betweenness. It connects the national network, NTUST and the tour.
Third, the 7 communities mostly follow the source files. The links between them come from entity resolution.
Limits: the graph is small, and the data has no research areas, so we cannot find research groups.
-->

---

## Demo video

**Demo video: 待錄影完成後補上 (to be added after recording)**

What the demo shows (commands in `video/script.md`):
1. `python run_all.py` - ontology → KG → RAG vs GraphRAG → graph ML, all offline
2. The ontology diagram and the KG (`kg/triples.csv` with source and method)
3. `python rag/demo.py --q 5` - GraphRAG path for a multi-hop question
4. `python rag/demo.py --q 4` - the honest tie
5. `figures/graph_ml.png` - communities and the bridge

<!--
Here is our demo video. [Play the video. If it is not embedded yet, run the demo live with handover/demo_steps.md.]
It shows the full pipeline running, the ontology and the knowledge graph,
a multi-hop GraphRAG question with the path, and the graph machine learning result.
-->

---

## Conclusion and references

**Conclusion.** An ontology-first design gives a KG where every fact is traceable; it answers multi-hop questions that text search cannot, and graph ML shows how the VR tour links to the organizations. Next: add research-interest data, link the KG back into the VR tour as a Q&A front end.

<div class="small">

- Lewis, P., Perez, E., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Advances in Neural Information Processing Systems 33 (NeurIPS 2020).
- Edge, D., Trinh, H., et al. (2024). From Local to Global: A Graph RAG Approach to Query-Focused Summarization. arXiv:2404.16130.
- Hogan, A., Blomqvist, E., et al. (2021). Knowledge Graphs. ACM Computing Surveys 54(4), Article 71, 1-37. doi:10.1145/3447772
- Blondel, V. D., Guillaume, J.-L., Lambiotte, R., Lefebvre, E. (2008). Fast unfolding of communities in large networks. J. Stat. Mech.: Theory and Experiment, P10008. doi:10.1088/1742-5468/2008/10/P10008
- Freeman, L. C. (1977). A set of measures of centrality based on betweenness. Sociometry 40(1), 35-41. doi:10.2307/3033543
- W3C (2012). OWL 2 Web Ontology Language, Second Edition. W3C Recommendation. W3C (2009). SKOS Simple Knowledge Organization System Reference. W3C Recommendation. schema.org; Wikidata. Tools: NetworkX, rdflib, owlrl, scikit-learn.
- Data: tacc.tw (Index, About); twisc.org; twisc-official.prlab.io (members); cs.ntust.edu.tw; NTUST Information Security Policy (PDF); IA Building floor sign; VR tour livetour.istaging.com/9369e4ab-f11a-40d5-a7d4-9ddd2ae29cc9, made by our team members with iStaging VR Maker. Web/PDF texts are AI-made summaries read on 2026-12-14.

</div>

<!--
To conclude: we designed the ontology first, so every fact in our graph can be traced to a source.
The graph answers multi-hop questions that text search cannot, and graph machine learning shows how the VR tour connects to the organizations.
In the future, we want to add research interest data and use the VR tour as a front end for questions.
These are our references and data sources. Thank you. We are happy to take questions.
-->
