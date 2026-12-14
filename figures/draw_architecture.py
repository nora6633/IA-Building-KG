"""
draw_architecture.py - end-to-end pipeline diagram for the slides: figures/architecture.png
data -> ontology -> ontology-guided extraction -> reasoner -> KG -> (queries, GraphRAG vs RAG, graph ML)
Numbers are read from the generated files, so the diagram stays in sync with the pipeline.
The figure is 13 x 6.7 inches with 11 pt text or larger, so it stays readable on a 16:9 slide.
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


BODY, TITLE, LINE = 11, 12, 0.19     # body/title font sizes (pt); body line height in inches (measured)


def box(ax, x, y_top, w, title, lines, color):
    """A titled box whose height follows its number of lines. Coordinates are inches. Returns (y, h)."""
    h = 0.5 + len(lines) * LINE + 0.12
    y = y_top - h
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.1", fc="white", ec=color, lw=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.4), w, 0.4, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc=color, ec=color, lw=2))
    ax.text(x + w / 2, y + h - 0.2, title, ha="center", va="center", color="white", fontsize=TITLE, weight="bold")
    ax.text(x + 0.1, y + h - 0.5, "\n".join(lines), ha="left", va="top", color=TEXT, fontsize=BODY, linespacing=1.42)
    return y, h


def arrow(ax, a, b, label="", dashed=False, where="above"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, lw=1.8, color=GREY,
                                 linestyle="--" if dashed else "-"))
    if label:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if where == "right":
            ax.text(mx + 0.08, my, label, ha="left", va="center", fontsize=10.5, color=TEXT2)
        else:
            ax.text(mx, my + 0.12, label, ha="center", va="bottom", fontsize=10.5, color=TEXT2)


def main():
    s = stats()
    fig = plt.figure(figsize=(13, 6.7))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6.7)
    ax.axis("off")
    ax.text(0.1, 6.48, "End-to-end pipeline (python run_all.py; offline, no paid API)", fontsize=14, color=TEXT,
            weight="bold", va="center")
    # columns: data | ontology + extraction | reasoner | KG + baseline | consumers
    X = [0.1, 2.69, 5.5, 8.07, 10.81]
    W = [2.05, 2.2, 1.85, 2.2, 2.1]
    box(ax, X[0], 4.75, W[0], "1. Data (data/)",
        ["6 web/PDF summaries", "(TACC, TWISC,", "IM dept, TWISC@NTUST", "members, NTUST", "security policy)",
         "floor_plan.csv", "(23 rows)", "tour.txt: VR tour", "5 panoramas, 6 tags,", "10 hotspots"], GREY)
    oy, _ = box(ax, X[1], 6.2, W[1], "2. Ontology",
                ["build_ontology.py", f"{s['classes']} classes, {s['obj']} object", f"+ {s['data']} data properties",
                 "rules R1-R7,", "constraints C1-C4", "aligned: schema.org,", "SKOS, Wikidata",
                 "-> ontology.ttl (OWL)"], BLUE)
    box(ax, X[1], 2.9, W[1], "3. Guided extraction",
        ["build_kg.py", "rule-based extractors", "per file", "entity resolution", "(alias table)", "check_triple():",
         "domain/range", f"-> {s['rej']} rejected, logged", "every triple:", "source + method"], BLUE)
    box(ax, X[2], 4.4, W[2], "4. Reasoner",
        ["reasoner.py", "(forward chaining)", "inverse, transitive,", "property chain,", "sub-property,",
         "symmetric, subclass", "constraints checked", "cross-check: owlrl"], BLUE)
    box(ax, X[3], 4.95, W[3], "5. Knowledge graph",
        ["NetworkX MultiDiGraph", "kg.graphml,", "triples.csv", f"{s['nodes']} entities", f"{s['triples']} triples:",
         f"  {s['ext']} extracted", f"  {s['rule']} rule-based", f"  {s['inf']} inferred"], ORANGE)
    box(ax, X[3], 2.0, W[3], "Baseline: RAG",
        ["text_rag.py: TF-IDF", "over 58 chunks of", "the same data/", "compare.py: same", "questions as",
         "GraphRAG (dashed)"], GREY)
    box(ax, X[4], 6.2, W[4], "Queries", ["queries.py", "class hierarchy +", "relation queries", "Q1-Q5 checks"], AQUA)
    box(ax, X[4], 4.35, W[4], "GraphRAG",
        ["graphrag.py", "link entities ->", "choose relations ->", "k-hop subgraph ->", "path + cited answer"], AQUA)
    box(ax, X[4], 1.95, W[4], "Graph ML", ["analyze.py", "degree, betweenness,", "Louvain communities", "-> insight"], AQUA)
    arrow(ax, (2.18, 4.3), (2.66, 5.0))
    arrow(ax, (2.18, 2.45), (2.66, 1.6))
    arrow(ax, (3.79, oy - 0.03), (3.79, 2.93), "guides", where="right")
    arrow(ax, (4.92, 1.6), (5.47, 2.45), "facts", where="right")
    arrow(ax, (4.92, 4.9), (5.47, 4.2), "rules", where="right")
    arrow(ax, (7.39, 3.6), (8.04, 3.6), "closure")
    arrow(ax, (10.3, 4.6), (10.78, 5.3))
    arrow(ax, (10.3, 3.4), (10.78, 3.4))
    arrow(ax, (10.3, 3.0), (10.78, 1.3))
    arrow(ax, (10.3, 1.2), (10.78, 3.0), dashed=True)
    fig.savefig(ROOT / "figures" / "architecture.png", dpi=200)
    print("Wrote figures/architecture.png")


if __name__ == "__main__":
    main()
