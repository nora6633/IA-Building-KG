# Video script (target 4 min 15 s; limit 3-5 min, file under 100 MB)

Follows the rubric's suggested structure. Read the **Say** lines; do the **Screen** actions.
Simple English, short sentences. Times are targets. Before recording, do the setup in
`handover/demo_steps.md` (Step 0) so every command is fast.

| Part | Time | Rubric item |
|---|---|---|
| 1. Team intro | 0:00-0:15 (15 s) | team intro ~15 s |
| 2. Problem and contributions | 0:15-1:30 (75 s) | problem/project/contributions 60-90 s |
| 3. Ontology walkthrough | 1:30-2:20 (50 s) | ontology 30-60 s |
| 4. System demo: KG, GraphRAG, graph ML | 2:20-4:00 (100 s) | demo 80-150 s |
| 5. Conclusion and references | 4:00-4:15 (15 s) | ~15 s |

---

## 1. Team intro (0:00-0:15)

**Screen:** slide 1 (title), then slide 3 (team).
**Say:** "Hello. We are Group 8: 朱維鴻, 蔣馥安 and 盧綺音. Our project is: From the IA Building Directory to a
Cybersecurity Knowledge Graph. We build an ontology, a knowledge graph, and GraphRAG for TWISC at NTUST."

## 2. Problem and contributions (0:15-1:30)

**Screen:** slide 4 (problem), then slide 5 (contributions), then slide 6 (dataset).
**Say:**
"Facts about the cybersecurity units in the IA Building are in many places: a floor sign, a VR tour,
web pages, and a security policy PDF. A visitor cannot ask questions that need several steps.
For example: which VR room shows the document about backups, and how many clicks is it from the entrance?

We have five contributions.
One: an ontology with 45 classes, 35 relations, 8 rules and 4 constraints. It reuses schema.org and Wikidata.
Two: a knowledge graph with 170 entities and 973 triples. Every triple has a source file and a method:
extracted, rule-based, or inferred.
Three: we compare traditional RAG and GraphRAG on the same questions. GraphRAG answers all six; RAG ties on one.
Four: graph machine learning finds what connects the VR tour to the organizations.
Five: the VR tour itself is part of the graph.

Our data is small: a floor sign, a VR tour, and six text files. The web and PDF texts are AI-made summaries,
so we only use facts that are in them."

## 3. Ontology walkthrough (1:30-2:20)

**Screen:** slide 7 (class hierarchy), then slide 8 (rules). Optionally open `ontology/ontology_relations.png`.
**Say:**
"This is the ontology. We designed it before the data. There are 12 top classes, like Person, Organization,
Place, VR panorama, VR tag, and Document. A distinguished professor is a full professor, which is a professor,
which is a person.
Relations have a domain and a range. For example, directs goes from a Person to a Research Center.
The reasoner adds new facts. For example, a professor is a member of the IM department, and the IM department
is part of NTUST, so the professor is affiliated with NTUST. No text says this directly.
The ontology also blocks wrong facts: 14 triples were rejected and logged."

## 4. System demo (2:20-4:00)

**Screen + Say (run in a terminal with a large font, in the project folder):**

1. (2:20) Run `.venv/bin/python run_all.py` - **say:** "One command runs the whole pipeline offline."
   *(If time is short, show the end of a run you recorded before: it ends with "All available steps finished.")*
2. (2:40) Open `kg/triples.csv` (scroll a few rows) - **say:** "This is the knowledge graph. Every row has a
   source file and a method." Point at one `inferred` row and its `rule` column.
3. (2:55) Run `.venv/bin/python rag/demo.py --q 5 --only graph` - **say:** "This is GraphRAG on a multi-hop
   question. It links 'backups' to a topic, follows the relations from the ontology, and prints the path:
   rule 13, the security policy, the PDF tag T5 in room R5, and the shortest path R1, R2, R3, R5.
   The answer is room R5, three clicks. Every fact shows its source."
4. (3:25) Run `.venv/bin/python rag/demo.py --q 4` - **say:** "Here is a fair comparison. On question four,
   the answer is one sentence in one document. Traditional RAG finds it too. It is a tie."
   Then show slide 11 (comparison table) - **say:** "On the other questions GraphRAG wins, because they need
   joins, counting, or paths."
5. (3:40) Open `figures/graph_ml.png` - **say:** "Graph machine learning: Louvain finds 7 communities. About
   42 percent of the shortest paths from the VR tour to the organizations go through the floor directory sign,
   and about 40 percent through the TWISC plaque. These are approximate shares of shortest paths.
   So the building directory is really the bridge."

## 5. Conclusion and references (4:00-4:15)

**Screen:** slide 14.
**Say:** "Designing the ontology first gave us a graph where every fact is traceable, and it answers multi-hop
questions that text search cannot. Our references and data sources are on this slide. Thank you."

---

## Demo checklist (before you press record)

- [ ] `.venv` exists and `.venv/bin/python run_all.py` ended with "All available steps finished." (see `handover/demo_steps.md`)
- [ ] Terminal font large (at least 18 pt), window wide enough that the GraphRAG path fits on one line
- [ ] Files ready to open: `kg/triples.csv`, `figures/graph_ml.png`, `ontology/ontology_relations.png`, `slides/Group8_William_IA-Building-KG.pdf`
- [ ] Commands typed in advance in a text file to copy-paste:
  - `.venv/bin/python run_all.py`
  - `.venv/bin/python rag/demo.py --q 5 --only graph`
  - `.venv/bin/python rag/demo.py --q 4`
- [ ] Do NOT say that an LLM was used: the optional LLM step was never run
- [ ] Say "approximate share of shortest paths" for 42% / 40%
- [ ] Subtitles (recommended by the rubric): the **Say** lines above can be used as the subtitle text
- [ ] Export as `.mp4`, 3-5 minutes, under 100 MB, named `Group8_William_IA-Building-KG.mp4` (planned name; the video is not recorded yet)
