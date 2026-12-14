"""
draw_architecture.py - end-to-end pipeline diagram for the slides: figures/architecture.png
data -> ontology -> ontology-guided extraction -> reasoner -> KG -> (queries, GraphRAG vs RAG, graph ML)
Numbers are read from the generated files, so the diagram stays in sync with the pipeline.
"""
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT, TEXT2 = "#1f1f1f", "#5f5f5f"
BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#8a8a8a"


def stats():
    onto = json.loads((ROOT / "ontology" / "ontology.json").read_text())
    rows = list(csv.DictReader(open(ROOT / "kg" / "triples.csv")))
    meth = Counter(r["method"] for r in rows)
    nodes = sum(1 for _ in open(ROOT / "kg" / "nodes.csv")) - 1
    rej = sum(1 for line in open(ROOT / "kg" / "rejected_triples.log") if line.strip() and not line.startswith("#"))
    return dict(classes=len(onto["classes"]), obj=len(onto["object_properties"]), data=len(onto["data_properties"]),
                triples=len(rows), nodes=nodes, ext=meth["extraction"], rule=meth["rule"], inf=meth["inferred"], rej=rej)


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc="white", ec=color, lw=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=color, ec=color, lw=2))
    ax.text(x + w / 2, y + h - 0.21, title, ha="center", va="center", color="white", fontsize=11, weight="bold")
    ax.text(x + 0.12, y + h - 0.6, body, ha="left", va="top", color=TEXT, fontsize=8.6, linespacing=1.45)


def arrow(ax, a, b, label=""):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=1.6, color=GREY))
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.12, label, ha="center", fontsize=8, color=TEXT2)


def main():
    s = stats()
    fig, ax = plt.subplots(figsize=(16, 7.2))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 7.2)
    ax.axis("off")
    box(ax, 0.2, 2.2, 2.6, 3.4, "1. Data (data/)",
        "6 web/PDF summaries\n(TACC, TWISC, IM dept,\nTWISC@NTUST members,\nNTUST security policy)\n"
        "floor_plan.csv (23 rows)\ntour.txt: VR tour\n5 panoramas, 6 tags,\n10 hotspots", GREY)
    box(ax, 3.4, 4.0, 2.9, 2.9, "2. Ontology",
        f"build_ontology.py\n{s['classes']} classes, {s['obj']} object +\n{s['data']} data properties\n"
        "rules R1-R7, constraints C1-C4\naligned: schema.org, SKOS,\nWikidata -> ontology.ttl (OWL)", BLUE)
    box(ax, 3.4, 0.3, 2.9, 3.2, "3. Guided extraction",
        "build_kg.py\nrule-based extractors per file\nentity resolution (alias table)\n"
        f"check_triple(): domain/range\n-> {s['rej']} rejected (logged)\nevery triple: source + method", BLUE)
    box(ax, 6.9, 2.2, 2.6, 3.0, "4. Reasoner",
        "reasoner.py (forward chaining)\ninverse, transitive,\nproperty chain, sub-property,\nsymmetric, subclass\n"
        "constraints checked\ncross-check: owlrl", BLUE)
    box(ax, 10.1, 2.2, 2.6, 3.0, "5. Knowledge graph",
        f"NetworkX MultiDiGraph\nkg.graphml, triples.csv\n{s['nodes']} entities\n{s['triples']} triples:\n"
        f"  {s['ext']} extracted\n  {s['rule']} rule-based\n  {s['inf']} inferred", ORANGE)
    box(ax, 13.3, 5.0, 2.5, 2.0, "Queries", "queries.py\nclass hierarchy +\nrelation queries\nQ1-Q5 checks", AQUA)
    box(ax, 13.3, 2.6, 2.5, 2.2, "GraphRAG", "graphrag.py\nlink entities ->\nchoose relations ->\nk-hop subgraph ->\npath + cited answer", AQUA)
    box(ax, 13.3, 0.2, 2.5, 2.2, "Graph ML", "analyze.py\ndegree, betweenness,\nLouvain communities\n-> insight", AQUA)
    box(ax, 10.1, 0.2, 2.6, 1.7, "Baseline: RAG", "text_rag.py: TF-IDF over\n58 chunks of the same data/\ncompare.py: same questions\nas GraphRAG (dashed)", GREY)
    arrow(ax, (2.8, 4.6), (3.4, 5.3), "")
    arrow(ax, (2.8, 3.0), (3.4, 2.2), "")
    arrow(ax, (4.85, 4.0), (4.85, 3.5), "guides")
    arrow(ax, (6.3, 2.0), (6.9, 3.0), "facts")
    arrow(ax, (6.3, 5.3), (6.9, 4.6), "rules")
    arrow(ax, (9.5, 3.7), (10.1, 3.7), "closure")
    arrow(ax, (12.7, 4.2), (13.3, 5.6))
    arrow(ax, (12.7, 3.7), (13.3, 3.7))
    arrow(ax, (12.7, 3.0), (13.3, 1.5))
    ax.annotate("", xy=(13.3, 3.0), xytext=(12.7, 1.1),
                arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.2, ls="--"))
    ax.text(0.2, 6.95, "End-to-end pipeline (python run_all.py; offline, no paid API)", fontsize=13, color=TEXT, weight="bold")
    fig.savefig(ROOT / "figures" / "architecture.png", dpi=150, bbox_inches="tight")
    print("Wrote figures/architecture.png")


if __name__ == "__main__":
    main()
