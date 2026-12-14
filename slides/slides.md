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
  section.fig { padding: 18px 28px 28px; }
  section.fig h2 { font-size: 26px; margin: 0 0 6px; }
  section.fig p { margin: 0; text-align: center; }
  section.fig img { max-width: 100%; max-height: 616px; width: auto; height: auto; }
---

<!-- _paginate: false -->
<!-- _class: lead -->

# From the IA Building Directory to a Cybersecurity Knowledge Graph

## Ontology + GraphRAG for NTUST's TWISC

Data Mining and Knowledge Discovery (EMI) - Final Project

**Group 8** - 朱維鴻（M11409320）、蔣馥安（M11409315）、盧綺音（M11509318）

Code: https://github.com/nora6633/IA-Building-KG

<!--
Hi everyone, we're Group 8.
Our project starts from two things in the IA Building: the floor directory sign by the elevators, and a VR tour of the building that we made ourselves.
From there we go to TWISC at NTUST, the cybersecurity research center on the second floor.
We built an ontology, a knowledge graph on top of it, and a GraphRAG system that answers questions. Then we ran some graph machine learning on the graph.
-->

---

<!-- _class: fig -->

## Our VR tour of the IA Building, drawn as a graph

![](../figures/tour_graph.png)

<!--
This is our VR tour drawn as a graph. Five panoramas, R1 to R5, connected by ten hotspots.
The six pink boxes are the tags we placed in the rooms, and the grey boxes are what each tag talks about.
The dashed arrows are things you can see in a panorama photo, like the floor directory sign in R2.
-->

---

## Outline

1. Team
2. Problem and related work
3. Contributions
4. Dataset
5. Ontology design
6. System: KG construction and GraphRAG
7. Traditional RAG vs GraphRAG
8. Graph ML and the knowledge we discovered
9. Demo video
10. References

<!--
A quick outline. We start with the problem and what we did.
Then the data, the ontology and the system.
After that we compare normal RAG with GraphRAG, show the graph ML results and the demo, and end with the references.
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
This is our team. 朱維鴻 is the leader, and 蔣馥安 and 盧綺音 are the members.
The whole project runs with one command, python run_all.py. It works offline and doesn't need a paid API.
-->

---

## Problem and related work

**Problem.** Facts about the IA Building's cybersecurity units sit in four places: a floor sign, a VR tour, web pages and a policy PDF. You can't easily ask a *multi-hop* question that needs several of them, like "which VR room shows the document about backups, and how far is it from the entrance?"

**Goal.** Design an ontology, build a KG with **provenance on every fact**, answer 5 competency questions, and look for structure with graph ML.

| Approach | What it does | Gap we address |
|---|---|---|
| Traditional RAG (Lewis et al., 2020) | vector search over text chunks | cannot join facts across files or count |
| GraphRAG (Edge et al., 2024) | LLM builds a graph from text | our graph is **ontology-guided** and every triple cites its source; no LLM needed |
| KGs and ontologies (Hogan et al., 2021; schema.org; Wikidata) | shared vocabularies | we **reuse** them and add a small domain layer |

<!--
Here's the problem. What we know about the cybersecurity units in this building is split across a floor sign, a VR tour, a few web pages and a security policy PDF.
Each one is fine on its own. But try this question: which VR room shows the document about backups, and how many clicks is that from the entrance?
To answer it you need the policy, the tour and the tags at the same time.
So our goal was to model the domain with an ontology, build a knowledge graph where every fact says which file it came from, and use it to answer five questions.
How is this different from related work? Normal RAG searches text chunks. Microsoft's GraphRAG has an LLM build the graph.
We build ours with rules that follow the ontology, so we don't need an LLM, and each fact points back to a file. We also reuse schema.org and Wikidata instead of making up everything ourselves.
-->

---

## Contributions

1. **Ontology:** 45 classes, 35 object + 21 data properties, 8 inference rules + 4 constraints; 26 of 45 classes aligned to schema.org / SKOS / Wikidata; OWL file cross-checked with the owlrl reasoner. → `ontology/ontology.ttl`, `ontology/ontology.md`
2. **Ontology-guided KG:** 170 entities, 973 triples, **every triple with source + method** (612 extracted / 217 rule-based / 144 inferred); 12 entities merged across files; 14 triples rejected by domain/range checks. → `kg/triples.csv`, `kg/rejected_triples.log`
3. **GraphRAG vs traditional RAG:** same 5 questions + 1 spare, 2 multi-hop; GraphRAG answers all 6 and prints the path it took; TF-IDF RAG ties only on Q4. → `rag/comparison.md`, `rag/demo.py`
4. **Graph ML:** degree, betweenness, Louvain (7 stable communities, Q = 0.70); the floor directory sign turns out to be the bridge between the VR tour and the organizations. → `graphml/analysis.md`
5. **VR tour in the KG:** our own iStaging VR Maker tour (5 panoramas, 6 tags, 10 hotspots) is part of the graph, so tour questions (rooms, clicks) are graph queries. → `kg/draw_tour.py`

<!--
We have five contributions. Each one has numbers and a file you can open to check.
First, the ontology: 45 classes, 35 relations, 21 data properties, 8 inference rules and 4 constraints. 26 of the classes come from schema.org, SKOS or Wikidata. We export it as OWL and check it with a standard reasoner, owlrl.
Second, the knowledge graph: 170 entities and 973 triples. For every triple you can see where it came from. It was either extracted from the text, made by one of our rules, or inferred by the reasoner. 14 triples didn't fit the ontology, so they were rejected and logged.
Third, we asked normal RAG and GraphRAG the same six questions. GraphRAG answered all six. RAG only tied on one.
Fourth, graph ML showed us what links the VR tour to the organizations. We'll come back to that.
Fifth, the VR tour is inside the graph too. So "how many clicks to the meeting room" is just a graph query.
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
Our data is small, but it's real.
The floor sign has 23 rows. The VR tour has 5 panoramas, 6 tags and 10 hotspots.
Then there's the security policy, and web pages about TACC, TWISC, the IM department and the TWISC members.
One thing to be clear about: the web and PDF texts are summaries made with an AI tool. They are not exact copies of the pages.
We only use facts that are in these files. If something is missing, we write it in a gaps log instead of guessing.
For example, nobody's research interests are in the data, and the lab rooms in the tour have no floor.
-->

---

## Ontology (1/2): classes and reuse

- **12 top classes:** Person, Organization, Role, Place, VRTour, VRPanorama, VRTag, Document, Program, Project, Topic, Event.
  They are **declared disjoint**: one thing can't be both a Person and a Place.
- **Reuse before inventing:** 26 of 45 classes are aligned to schema.org / SKOS / Wikidata
  (11 equivalent + 12 subClassOf + 3 closeMatch).
- **19 new classes** for our domain, e.g. the VRTag subtypes, PolicyRule, ResearchCenter.
- **The hierarchy helps queries:** DistinguishedProfessor ⊑ FullProfessor ⊑ Professor ⊑ Person,
  so asking for all professors also returns the distinguished professor.

The next two slides show the class hierarchy and the object relations.

<!--
This is the ontology. It's the model we designed before we touched the data.
There are 12 top classes: Person, Organization, Place, VR panorama, VR tag, Document, Topic and a few more.
They are disjoint, so one thing can't be both a person and a place.
When a standard already existed, we used it. 26 classes match schema.org, SKOS or Wikidata. Our Place, for example, is schema.org's Place.
We only added 19 new classes, like the VR tag types and PolicyRule.
The hierarchy helps when you query. A distinguished professor is a full professor, a full professor is a professor, and a professor is a person.
So if you ask for all professors, the distinguished professor shows up too.
-->

---

<!-- _class: fig -->

## Ontology: class hierarchy

![](../ontology/ontology_hierarchy.png)

<!--
Here is the full class hierarchy. Each column is a group of top classes, and the indent shows subclasses.
The color tells you where the class comes from: reused from schema.org, SKOS or Wikidata, or new in our ontology.
-->

---

<!-- _class: fig -->

## Ontology: object relations

![](../ontology/ontology_relations.png)

<!--
And these are the object relations between the classes. Each arrow goes from the domain to the range.
For example, leadsTo connects one VR panorama to another, and talksAbout goes from a VR tag to what it describes.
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
Each relation has a domain and a range. For example, "directs" goes from a Person to a Research Center.
We have 8 inference rules. Here are three of them.
R1 is transitive. The teachers' office is on 10F, and 10F is in the IA Building, so the office is in the IA Building.
R2 is an inverse. If P02 is a member of the IM department, then the IM department has P02 as a member.
R3 is a chain, and it's the interesting one. P02 is in the IM department, and the IM department is part of NTUST. So P02 is affiliated with NTUST.
No file says that sentence. The reasoner adds it.
Constraints do the opposite job: they block facts. Our checker rejected 14 triples that broke the domain or range rules, and wrote them to a log.
The mapping line at the bottom shows one row of the floor sign becoming a research center, TACC, on the second floor.
Every fact carries a label: extracted, rule, or inferred.
-->

---

## System (1/2): ontology-guided KG construction

1. **Input:** 6 web/PDF summaries, the floor sign (`floor_plan.csv`) and the VR tour (`tour.txt`).
2. **Guided extraction:** one rule-based extractor per file; an alias table merges names that mean the same thing. `check_triple()` tests domain and range: **14 triples rejected** and logged.
3. **Reasoner:** forward chaining with the ontology rules, cross-checked with owlrl. Every inferred triple stores its rule and premise sources.
4. **Storage:** NetworkX MultiDiGraph (`kg.graphml`) + OWL/Turtle (`ontology.ttl`): 170 entities, 973 triples, each with source + method.
5. **Use:** queries, GraphRAG and graph ML read the KG; the baseline RAG reads the same data files.

**Query using the hierarchy:** `instances('Professor')` → 13 persons (7 Full, 1 Distinguished, 2 Associate, 3 Assistant).

<!--
Here is how we build the graph, and it runs with one command.
We start from the data files and the ontology. Each extractor reads one file and finds the entities.
It uses an alias table to merge names that mean the same thing, like the Chinese and English names of the IM department.
Before a triple goes into the graph, we check it against the ontology. If it doesn't fit, it goes to the log.
Then the reasoner adds new facts with the rules, and we store the graph with NetworkX.
On the right are the three things that use the graph: queries, GraphRAG and graph ML.
Normal RAG reads the same data files, so the comparison is fair.
-->

---

<!-- _class: fig -->

## System: end-to-end pipeline

![](../figures/architecture.png)

<!--
This is the same pipeline as a picture. Data on the left, then the ontology and the guided extraction, the reasoner, and the knowledge graph.
On the right are the three parts that use the graph. The dashed arrow is the baseline RAG, which answers the same questions for the comparison.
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
Here's how GraphRAG handles a multi-hop question.
Question 5 asks: which VR room has a tag for the document about backups, and how many clicks is it from the entrance?
First it finds the entities. The word "backups" links to the topic Backup.
Next, the ontology tells it which relations to follow.
Then it takes a small subgraph around those entities: 50 nodes and 56 edges.
Now it walks. Backup is the topic of rule 13, and rule 13 is part of the security policy. The PDF tag T5 talks about that policy, and T5 is in room R5.
After that it's a shortest path from the entrance, R1, to R5.
The answer is room R5, three clicks. Every step cites a source file. You'll see it run in the demo.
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

**Why:** GraphRAG wins when the answer needs facts from several files, counting, or a path. The ontology says which relations to follow, and entity resolution connects the files. When the answer is **one sentence in one document** (Q4), RAG does just as well.
<p class="small">¹ Q1's 1/3 key-fact score for RAG is a loose string match ("NTUST" inside "TWISC@NTUST"); the answer contains no director name. Full table with evidence and paths: rag/comparison.md.</p>

<!--
We gave both systems the same questions.
Normal RAG here is TF-IDF search over 58 text chunks. It copies the sentences that match best. GraphRAG uses our knowledge graph.
GraphRAG did better on five of the six.
Take question 2, which asks how many members are in each department. RAG finds the right member list, but it can't count. GraphRAG says 8 in IM and 5 in computer science.
Questions 3 and 5 are multi-hop. RAG finds some of the right text, but it can't connect facts from different files.
Question 4 is a tie. The answer is one sentence in the policy, so text search finds it easily, and it even keeps the original wording.
-->

---

## Graph ML: what we discovered

**Methods:** degree, betweenness centrality and Louvain communities on the asserted facts (NetworkX).

- **Bridge:** the VR tour reaches the organizations through photographed signs: about **42%** of VR→organization shortest paths pass through the **floor directory** and about **40%** through the **TWISC@NTUST plaque** (approximate share of shortest paths).
- **Broker:** TACC has the highest betweenness (0.435), higher than the node with the most connections (the floor directory, 25 neighbours, 0.332).
- **Communities:** Louvain finds 7 stable communities (Q = 0.70). They mostly follow the source files; the links between them come from entity resolution.

**Limits:** small graph (170 nodes, 253 asserted edges); no research-area data; undirected, unweighted.

<!--
Now graph ML. We used degree centrality, betweenness centrality and Louvain community detection.
The result we like most: the VR tour connects to the organizations through two signs that we photographed, not through the tags.
About 42 percent of the shortest paths from VR nodes to organizations go through the floor directory sign. About 40 percent go through the TWISC plaque. These are approximate shares of shortest paths.
It fits our title: the building directory really is the bridge.
TACC has the highest betweenness. It sits between the national network, NTUST and the tour.
And the 7 communities mostly match the source files. What connects them is entity resolution.
The limits: the graph is small, and there is no research-area data, so we can't find research groups.
-->

---

<!-- _class: fig -->

## Graph ML: the knowledge graph and its communities

![](../figures/graph_ml_network.png)

<!--
This is the graph itself. Each color is a Louvain community, and a bigger node has higher betweenness.
The outlined squares are the VR tour nodes. You can see them reach the organizations through IA_FloorDirectory and TWISC_NTUST.
-->

---

<!-- _class: fig -->

## Graph ML: top 10 nodes

![](../figures/graph_ml_top10.png)

<!--
On the left, the nodes with the most neighbours. The floor directory is first with 25.
On the right, betweenness. TACC is first, even though it has fewer neighbours than the floor directory.
-->

---

## Demo video

What the demo shows (commands in `video/script.md`):
1. `python run_all.py` - ontology → KG → RAG vs GraphRAG → graph ML, all offline
2. The ontology diagram and the KG (`kg/triples.csv` with source and method)
3. `python rag/demo.py --q 5` - GraphRAG path for a multi-hop question
4. `python rag/demo.py --q 4` - the tie
5. `figures/graph_ml.png` - communities and the bridge

<!--
Here's our demo video. [Play the video. If it isn't embedded yet, run the demo live with handover/demo_steps.md.]
You'll see the whole pipeline run, then the ontology and the knowledge graph.
After that, GraphRAG answers a multi-hop question and prints its path, and we finish with the graph ML result.
-->

---

## Conclusion and references

**Conclusion.** Because we designed the ontology first, every fact in the KG can be traced to a file. The KG answers multi-hop questions that text search can't, and graph ML shows how the VR tour connects to the organizations. Next: add research-interest data, and link the KG back into the VR tour as a Q&A front end.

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
To wrap up. We designed the ontology first, so every fact in the graph can be traced back to a file.
The graph answers multi-hop questions that text search can't. And graph ML showed us that two signs are what tie the tour to the organizations.
Next, we'd like to add research-interest data, and let people ask questions from inside the VR tour.
Our references and data sources are on this slide. Thanks for listening. We're happy to take questions.
-->
