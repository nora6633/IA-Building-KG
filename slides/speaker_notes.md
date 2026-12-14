# Speaker notes (generated from slides.md - edit slides.md, not this file)

## Slide 1: From the IA Building Directory to a Cybersecurity Knowledge Graph

Hi everyone, we're Group 8.
Our project starts from two things in the IA Building: the floor directory sign by the elevators, and a VR tour of the building that we made ourselves.
From there we go to TWISC at NTUST, the cybersecurity research center on the second floor.
We built an ontology, a knowledge graph on top of it, and a GraphRAG system that answers questions. Then we ran some graph machine learning on the graph.

## Slide 2: Our VR tour of the IA Building, drawn as a graph

This is our VR tour drawn as a graph. Five panoramas, R1 to R5, connected by ten hotspots.
The six pink boxes are the tags we placed in the rooms, and the grey boxes are what each tag talks about.
The dashed arrows are things you can see in a panorama photo, like the floor directory sign in R2.

## Slide 3: Outline

A quick outline. We start with the problem and what we did.
Then the data, the ontology and the system.
After that we compare normal RAG with GraphRAG, show the graph ML results and the demo, and end with the references.

## Slide 4: Team

This is our team. 朱維鴻 is the leader, and 蔣馥安 and 盧綺音 are the members.
The whole project runs with one command, python run_all.py. It works offline and doesn't need a paid API.

## Slide 5: Problem and related work

Here's the problem. What we know about the cybersecurity units in this building is split across a floor sign, a VR tour, a few web pages and a security policy PDF.
Each one is fine on its own. But try this question: which VR room shows the document about backups, and how many clicks is that from the entrance?
To answer it you need the policy, the tour and the tags at the same time.
So our goal was to model the domain with an ontology, build a knowledge graph where every fact says which file it came from, and use it to answer five questions.
How is this different from related work? Normal RAG searches text chunks. Microsoft's GraphRAG has an LLM build the graph.
We build ours with rules that follow the ontology, so we don't need an LLM, and each fact points back to a file. We also reuse schema.org and Wikidata instead of making up everything ourselves.

## Slide 6: Contributions

We have five contributions. Each one has numbers and a file you can open to check.
First, the ontology: 45 classes, 35 relations, 21 data properties, 8 inference rules and 4 constraints. 26 of the classes come from schema.org, SKOS or Wikidata. We export it as OWL and check it with a standard reasoner, owlrl.
Second, the knowledge graph: 170 entities and 973 triples. For every triple you can see where it came from. It was either extracted from the text, made by one of our rules, or inferred by the reasoner. 14 triples didn't fit the ontology, so they were rejected and logged.
Third, we asked normal RAG and GraphRAG the same six questions. GraphRAG answered all six. RAG only tied on one.
Fourth, graph ML showed us what links the VR tour to the organizations. We'll come back to that.
Fifth, the VR tour is inside the graph too. So "how many clicks to the meeting room" is just a graph query.

## Slide 7: Dataset

Our data is small, but it's real.
The floor sign has 23 rows. The VR tour has 5 panoramas, 6 tags and 10 hotspots.
Then there's the security policy, and web pages about TACC, TWISC, the IM department and the TWISC members.
One thing to be clear about: the web and PDF texts are summaries made with an AI tool. They are not exact copies of the pages.
We only use facts that are in these files. If something is missing, we write it in a gaps log instead of guessing.
For example, nobody's research interests are in the data, and the lab rooms in the tour have no floor.

## Slide 8: Ontology (1/2): classes and reuse

This is the ontology. It's the model we designed before we touched the data.
There are 12 top classes: Person, Organization, Place, VR panorama, VR tag, Document, Topic and a few more.
They are disjoint, so one thing can't be both a person and a place.
When a standard already existed, we used it. 26 classes match schema.org, SKOS or Wikidata. Our Place, for example, is schema.org's Place.
We only added 19 new classes, like the VR tag types and PolicyRule.
The hierarchy helps when you query. A distinguished professor is a full professor, a full professor is a professor, and a professor is a person.
So if you ask for all professors, the distinguished professor shows up too.

## Slide 9: Ontology: class hierarchy

Here is the full class hierarchy. Each column is a group of top classes, and the indent shows subclasses.
The color tells you where the class comes from: reused from schema.org, SKOS or Wikidata, or new in our ontology.

## Slide 10: Ontology: object relations

And these are the object relations between the classes. Each arrow goes from the domain to the range.
For example, leadsTo connects one VR panorama to another, and talksAbout goes from a VR tag to what it describes.

## Slide 11: Ontology (2/2): relations, rules, mapping

Each relation has a domain and a range. For example, "directs" goes from a Person to a Research Center.
We have 8 inference rules. Here are three of them.
R1 is transitive. The teachers' office is on 10F, and 10F is in the IA Building, so the office is in the IA Building.
R2 is an inverse. If P02 is a member of the IM department, then the IM department has P02 as a member.
R3 is a chain, and it's the interesting one. P02 is in the IM department, and the IM department is part of NTUST. So P02 is affiliated with NTUST.
No file says that sentence. The reasoner adds it.
Constraints do the opposite job: they block facts. Our checker rejected 14 triples that broke the domain or range rules, and wrote them to a log.
The mapping line at the bottom shows one row of the floor sign becoming a research center, TACC, on the second floor.
Every fact carries a label: extracted, rule, or inferred.

## Slide 12: System (1/2): ontology-guided KG construction

Here is how we build the graph, and it runs with one command.
We start from the data files and the ontology. Each extractor reads one file and finds the entities.
It uses an alias table to merge names that mean the same thing, like the Chinese and English names of the IM department.
Before a triple goes into the graph, we check it against the ontology. If it doesn't fit, it goes to the log.
Then the reasoner adds new facts with the rules, and we store the graph with NetworkX.
On the right are the three things that use the graph: queries, GraphRAG and graph ML.
Normal RAG reads the same data files, so the comparison is fair.

## Slide 13: System: end-to-end pipeline

This is the same pipeline as a picture. Data on the left, then the ontology and the guided extraction, the reasoner, and the knowledge graph.
On the right are the three parts that use the graph. The dashed arrow is the baseline RAG, which answers the same questions for the comparison.

## Slide 14: System (2/2): GraphRAG with multi-hop reasoning

Here's how GraphRAG handles a multi-hop question.
Question 5 asks: which VR room has a tag for the document about backups, and how many clicks is it from the entrance?
First it finds the entities. The word "backups" links to the topic Backup.
Next, the ontology tells it which relations to follow.
Then it takes a small subgraph around those entities: 50 nodes and 56 edges.
Now it walks. Backup is the topic of rule 13, and rule 13 is part of the security policy. The PDF tag T5 talks about that policy, and T5 is in room R5.
After that it's a shortest path from the entrance, R1, to R5.
The answer is room R5, three clicks. Every step cites a source file. You'll see it run in the demo.

## Slide 15: Traditional RAG vs GraphRAG (same questions)

We gave both systems the same questions.
Normal RAG here is TF-IDF search over 58 text chunks. It copies the sentences that match best. GraphRAG uses our knowledge graph.
GraphRAG did better on five of the six.
Take question 2, which asks how many members are in each department. RAG finds the right member list, but it can't count. GraphRAG says 8 in IM and 5 in computer science.
Questions 3 and 5 are multi-hop. RAG finds some of the right text, but it can't connect facts from different files.
Question 4 is a tie. The answer is one sentence in the policy, so text search finds it easily, and it even keeps the original wording.

## Slide 16: Graph ML: what we discovered

Now graph ML. We used degree centrality, betweenness centrality and Louvain community detection.
The result we like most: the VR tour connects to the organizations through two signs that we photographed, not through the tags.
About 42 percent of the shortest paths from VR nodes to organizations go through the floor directory sign. About 40 percent go through the TWISC plaque. These are approximate shares of shortest paths.
It fits our title: the building directory really is the bridge.
TACC has the highest betweenness. It sits between the national network, NTUST and the tour.
And the 7 communities mostly match the source files. What connects them is entity resolution.
The limits: the graph is small, and there is no research-area data, so we can't find research groups.

## Slide 17: Graph ML: the knowledge graph and its communities

This is the graph itself. Each color is a Louvain community, and a bigger node has higher betweenness.
The outlined squares are the VR tour nodes. You can see them reach the organizations through IA_FloorDirectory and TWISC_NTUST.

## Slide 18: Graph ML: top 10 nodes

On the left, the nodes with the most neighbours. The floor directory is first with 25.
On the right, betweenness. TACC is first, even though it has fewer neighbours than the floor directory.

## Slide 19: Demo video

Here's our demo video. [Play the video. If it isn't embedded yet, run the demo live with handover/demo_steps.md.]
You'll see the whole pipeline run, then the ontology and the knowledge graph.
After that, GraphRAG answers a multi-hop question and prints its path, and we finish with the graph ML result.

## Slide 20: Conclusion and references

To wrap up. We designed the ontology first, so every fact in the graph can be traced back to a file.
The graph answers multi-hop questions that text search can't. And graph ML showed us that two signs are what tie the tour to the organizations.
Next, we'd like to add research-interest data, and let people ask questions from inside the VR tour.
Our references and data sources are on this slide. Thanks for listening. We're happy to take questions.
