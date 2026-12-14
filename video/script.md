# Video script (aim for about 4 min 15 s; the limit is 3-5 min and under 100 MB)

The parts follow the order the rubric suggests. Read the **Say** lines out loud and do the **Screen** steps.
The times are targets, not rules. Do Step 0 in `handover/demo_steps.md` before you record, so every command runs fast.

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
**Say:** "Hi, we're Group 8: 朱維鴻, 蔣馥安 and 盧綺音. Our project is called From the IA Building Directory to a
Cybersecurity Knowledge Graph. We built an ontology, a knowledge graph and GraphRAG around TWISC at NTUST."

## 2. Problem and contributions (0:15-1:30)

**Screen:** slide 4 (problem), then slide 5 (contributions), then slide 6 (dataset).
**Say:**
"What we know about the cybersecurity units in the IA Building is split up. Some of it is on a floor sign,
some is in a VR tour, and the rest is in web pages and a security policy PDF.
So a question like this is hard: which VR room shows the document about backups, and how many clicks is it
from the entrance? You need three of those sources at once.

Here's what we made.
An ontology with 45 classes, 35 relations, 8 rules and 4 constraints. Where we could, we reused schema.org and Wikidata.
A knowledge graph with 170 entities and 973 triples. Each triple says which file it came from, and whether it
was extracted, made by a rule, or inferred.
A comparison of normal RAG and GraphRAG on the same six questions. GraphRAG answered all six. RAG tied on one.
Graph ML, which showed us what links the VR tour to the organizations.
And the VR tour itself is part of the graph.

The data is small: a floor sign, a VR tour and six text files. The web and PDF texts are summaries made
with an AI tool, so we only use facts that are written in them."

## 3. Ontology walkthrough (1:30-2:20)

**Screen:** slide 7 (class hierarchy), then slide 8 (rules). You can also open `ontology/ontology_relations.png`.
**Say:**
"This is the ontology. We designed it before we looked at the data. There are 12 top classes, like Person,
Organization, Place, VR panorama, VR tag and Document. A distinguished professor is a full professor,
a full professor is a professor, and a professor is a person.
Every relation has a domain and a range. For example, directs goes from a Person to a Research Center.
The reasoner adds facts nobody wrote down. A professor is in the IM department, the IM department is part
of NTUST, so the professor is affiliated with NTUST.
The ontology also stops bad facts. 14 triples didn't fit, so they were rejected and logged."

## 4. System demo (2:20-4:00)

**Screen + Say** (use a terminal with a large font, opened in the project folder):

1. (2:20) Run `.venv/bin/python run_all.py`. **Say:** "One command runs the whole pipeline, offline."
   *(If you're short on time, show the end of an earlier run instead. The last line is "All available steps finished.")*
2. (2:40) Open `kg/triples.csv` and scroll a few rows. **Say:** "This is the knowledge graph. Each row has a
   source file and a method." Point at one `inferred` row and its `rule` column.
3. (2:55) Run `.venv/bin/python rag/demo.py --q 5 --only graph`. **Say:** "This is GraphRAG on a multi-hop
   question. It links the word 'backups' to a topic and follows the relations the ontology picks.
   Here's the path: rule 13, the security policy, the PDF tag T5 in room R5, then the shortest path
   R1, R2, R3, R5. So the answer is room R5, three clicks, and every fact shows its source."
4. (3:25) Run `.venv/bin/python rag/demo.py --q 4`. **Say:** "Question four is different. The answer is one
   sentence in one document, so normal RAG finds it too. That one is a tie."
   Then show slide 11 (comparison table). **Say:** "GraphRAG wins the others, because they need facts from
   several files, counting, or a path."
5. (3:40) Open `figures/graph_ml.png`. **Say:** "For graph ML, Louvain finds 7 communities. About 42 percent
   of the shortest paths from the VR tour to the organizations go through the floor directory sign, and about
   40 percent through the TWISC plaque. These are approximate shares of shortest paths.
   So the building directory really is the bridge."

## 5. Conclusion and references (4:00-4:15)

**Screen:** slide 14.
**Say:** "Because we designed the ontology first, every fact in the graph can be traced to a file, and the
graph can answer multi-hop questions that text search can't. Our references and data sources are on this
slide. Thanks for watching."

---

## Demo checklist (before you press record)

- [ ] `.venv` exists and `.venv/bin/python run_all.py` ended with "All available steps finished." (see `handover/demo_steps.md`)
- [ ] Terminal font is large (at least 18 pt) and the window is wide enough for the GraphRAG path to fit on one line
- [ ] Files ready to open: `kg/triples.csv`, `figures/graph_ml.png`, `ontology/ontology_relations.png`, `slides/Group8_William_IA-Building-KG.pdf`
- [ ] Commands saved in a text file so you can copy and paste them:
  - `.venv/bin/python run_all.py`
  - `.venv/bin/python rag/demo.py --q 5 --only graph`
  - `.venv/bin/python rag/demo.py --q 4`
- [ ] Do NOT say we used an LLM. The optional LLM step was never run
- [ ] For 42% / 40%, say "approximate share of shortest paths"
- [ ] Subtitles (the rubric recommends them): you can use the **Say** lines above as the subtitle text
- [ ] Export as `.mp4`, 3-5 minutes, under 100 MB, named `Group8_William_IA-Building-KG.mp4` (planned name; the video is not recorded yet)
