# Speaker notes (generated from slides.md - edit slides.md, not this file)

## Slide 1: From the IA Building Directory to a Cybersecurity Knowledge Graph

Hello everyone. Our project is called "From the IA Building Directory to a Cybersecurity Knowledge Graph".
We start from a real thing: the floor directory sign in the IA Building at NTUST, and a VR tour of the building.
We connect it to the cybersecurity research center on the second floor, TWISC at NTUST.
We build an ontology, a knowledge graph, a GraphRAG question answering system, and we run graph machine learning on it.
The picture shows the VR tour as a graph: five panoramas and six tags.

## Slide 2: Outline

This is our outline. First the problem and our contributions.
Then the data, the ontology, and the system.
Then we compare traditional RAG with GraphRAG, show graph machine learning, a demo video, and references.

## Slide 3: Team

We are Group 8. Our leader is 朱維鴻. Our members are 蔣馥安 and 盧綺音.
All our code runs with one command, python run_all.py, and it does not need any paid API.

## Slide 4: Problem and related work

Here is the problem. The information about the cybersecurity units in the IA Building is in many places:
a floor sign, a VR tour, some web pages, and a security policy PDF.
A visitor cannot easily ask questions that need several steps, like:
"Which VR room shows the document about backups, and how many clicks is it from the entrance?"
Our goal is to model this domain with an ontology, build a knowledge graph where every fact says where it came from,
and answer five questions.
Compared with related work: normal RAG only searches text. Microsoft's GraphRAG uses an LLM to build the graph.
Our graph is guided by an ontology, and every fact has a source file. We reuse schema.org and Wikidata.

## Slide 5: Contributions

We have five contributions. Each one has numbers and a file you can check.
One: an ontology with 45 classes, 35 relations and 21 data properties, 8 inference rules and 4 constraints.
26 classes reuse schema.org, SKOS or Wikidata. We export it as OWL and check it with a standard reasoner.
Two: a knowledge graph with 170 entities and 973 triples. Every triple says its source file and its method:
extracted from the text, made by a rule, or inferred by the reasoner. The ontology rejected 14 wrong triples.
Three: we compare traditional RAG and GraphRAG on the same questions. GraphRAG answers all six. RAG only ties on one.
Four: graph machine learning finds a bridge between the VR tour and the organizations.
Five: the VR tour itself is inside the graph, so we can ask about rooms and clicks.

## Slide 6: Dataset

This is our data. It is small but real.
The floor sign has 23 rows. The VR tour has 5 panoramas, 6 tags and 10 hotspots.
We also use a security policy PDF and four web pages about TACC, TWISC, the IM department and the TWISC members.
Important: the web and PDF files are summaries made by an AI tool, not exact copies of the pages.
We only use facts that are in these files. When the data does not say something, we write it in a gaps log.
For example, no person has research interests in the data, and the lab rooms in the tour have no floor.

## Slide 7: Ontology (1/2): classes and reuse

This is the ontology: the abstract model, before any data.
We have 12 top classes, like Person, Organization, Place, VR panorama, VR tag, Document and Topic.
They are disjoint: a thing cannot be both a person and a place.
We reuse existing vocabularies. 26 classes match schema.org, SKOS or Wikidata. For example, our Place is schema.org Place.
We add 19 new classes for our domain, for example the VR tag types and PolicyRule.
The hierarchy matters: a distinguished professor is a full professor, which is a professor, which is a person.
So when we ask for all professors, we also get the distinguished professor.

## Slide 8: Ontology (2/2): relations, rules, mapping

Relations connect classes. Each relation has a domain and a range.
For example, "directs" goes from a Person to a Research Center.
We have 8 inference rules. Three examples:
R1 is transitive: if an office is on the 10th floor, and the 10th floor is in the IA Building, then the office is in the IA Building.
R2 is inverse: if a professor is a member of a department, the department has that professor as a member.
R3 is a chain: member of the IM department, plus the IM department is part of NTUST, gives: affiliated with NTUST. No text says this directly. The reasoner adds it.
We also have constraints. Our checker rejected 14 triples that broke domain or range rules, and wrote them in a log.
At the bottom, you see how one row of the floor sign becomes a research center on the second floor.
Every fact is labeled: extracted, rule-based, or inferred.

## Slide 9: System (1/2): ontology-guided KG construction

This is our whole pipeline. It runs with one command.
Step one, the data files. Step two, the ontology. Step three, extraction guided by the ontology:
each extractor reads one file, finds entities, and merges names that mean the same thing with an alias table.
Before a triple goes into the graph, we check it against the ontology. Wrong triples go to a log.
Step four, the reasoner adds new facts with the rules. Step five, the knowledge graph, stored with NetworkX.
On the right, three things use the graph: queries, GraphRAG, and graph machine learning.
Traditional RAG uses the same data files, so the comparison is fair.

## Slide 10: System (2/2): GraphRAG with multi-hop reasoning

Here is how GraphRAG answers a multi-hop question. Question five asks which VR room has a tag for the document about backups,
and how many clicks it takes from the entrance.
Step one: we find the entities in the question. The word "backups" links to the topic Backup.
Step two: the ontology tells us which relations to follow.
Step three: we take a small subgraph around the entities.
Step four: we walk the path. Backup is the topic of rule 13. Rule 13 is part of the security policy.
The PDF tag T5 talks about that policy, and T5 is in room R5. Then a shortest path from the entrance R1 to R5.
Step five: the answer is room R5, three clicks. Every step cites its source file.
We will show this live in the demo.

## Slide 11: Traditional RAG vs GraphRAG (same questions)

We asked the same questions to both systems.
Traditional RAG uses TF-IDF vector search over 58 text chunks and copies the best sentences.
GraphRAG uses our knowledge graph.
GraphRAG is better on five questions. These questions need joins across files, counting, or paths.
For example, question two needs counting: 8 members in IM, 5 in computer science. RAG finds the right list but cannot count.
Questions three and five are multi-hop. RAG finds some correct text, but it cannot connect the facts.
Question four is a tie, and we want to be honest about it. The answer is written in one sentence of one document,
so text search finds it well, and it keeps the original wording.

## Slide 12: Graph ML: what we discovered

Now graph machine learning. We used degree centrality, betweenness centrality, and Louvain community detection.
Our main insight: the VR tour connects to the organizations through two photographed signs, not through the tags.
About 42 percent of the shortest paths from VR nodes to organizations pass through the floor directory sign,
and about 40 percent pass through the TWISC plaque. These are approximate shares of shortest paths.
This matches our title: the building directory is really the bridge.
Second, TACC has the highest betweenness. It connects the national network, NTUST and the tour.
Third, the 7 communities mostly follow the source files. The links between them come from entity resolution.
Limits: the graph is small, and the data has no research areas, so we cannot find research groups.

## Slide 13: Demo video

Here is our demo video. [Play the video. If it is not embedded yet, run the demo live with handover/demo_steps.md.]
It shows the full pipeline running, the ontology and the knowledge graph,
a multi-hop GraphRAG question with the path, and the graph machine learning result.

## Slide 14: Conclusion and references

To conclude: we designed the ontology first, so every fact in our graph can be traced to a source.
The graph answers multi-hop questions that text search cannot, and graph machine learning shows how the VR tour connects to the organizations.
In the future, we want to add research interest data and use the VR tour as a front end for questions.
These are our references and data sources. Thank you. We are happy to take questions.
