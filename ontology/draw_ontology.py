"""
draw_ontology.py - draws the ontology from ontology.json (no graphviz needed).

Outputs (in ontology/):
  ontology_hierarchy.png  - the is-a (subClassOf) tree, colored by schema.org alignment
  ontology_relations.png  - object relations between the main classes (domain -> range)
  ontology_diagram.png    - both panels side by side (used in the slides)

Run:  .venv/bin/python ontology/draw_ontology.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ONTO = json.loads((HERE / "ontology.json").read_text())

ALIGN_COLOR = {"equivalent": "#2b6cb0", "subClassOf": "#63a4e8", "closeMatch": "#b8d4f0", None: "#f2c14e"}
GROUP_COLOR = {"agent": "#c6dbef", "place": "#c7e9c0", "vr": "#fbb4c4", "doc": "#fdd0a2",
               "other": "#dadaeb"}


# ---------------------------------------------------------------------------
# panel 1: class hierarchy (tidy tree, root on the left)
# ---------------------------------------------------------------------------
def draw_hierarchy(ax):
    children = {}
    for c, d in ONTO["classes"].items():
        children.setdefault(d["parent"], []).append(c)
    pos, counter = {}, [0]

    def place(node, depth):
        kids = children.get(node, [])
        if not kids:
            y = counter[0]
            counter[0] += 1
        else:
            ys = [place(k, depth + 1) for k in kids]
            y = sum(ys) / len(ys)
        pos[node] = (depth, -y)
        return y

    place("Thing", 0)
    for node, (x, y) in pos.items():
        parent = ONTO["classes"].get(node, {}).get("parent")
        if parent:
            px, py = pos[parent]
            ax.plot([px + 0.42, px + 0.55, px + 0.55, x - 0.05], [py, py, y, y], color="#888", lw=0.8, zorder=1)
    for node, (x, y) in pos.items():
        align = ONTO["classes"].get(node, {}).get("alignment")
        kind = align[0] if align else None
        color = "#eeeeee" if node == "Thing" else ALIGN_COLOR[kind]
        ax.text(x, y, node, ha="left", va="center", fontsize=8.5, zorder=2,
                color="white" if kind == "equivalent" else "black",
                bbox=dict(boxstyle="round,pad=0.25", fc=color, ec="#555", lw=0.6))
    ax.set_xlim(-0.2, 4.8)
    ax.set_ylim(-counter[0], 1)
    ax.axis("off")
    ax.set_title(f"Class hierarchy (is-a): {len(ONTO['classes'])} classes", fontsize=13, loc="left")
    handles = [Patch(fc=ALIGN_COLOR["equivalent"], ec="#555", label="= schema.org class (equivalent)"),
               Patch(fc=ALIGN_COLOR["subClassOf"], ec="#555", label="narrower than a schema.org class"),
               Patch(fc=ALIGN_COLOR["closeMatch"], ec="#555", label="close match only"),
               Patch(fc=ALIGN_COLOR[None], ec="#555", label="new class (no schema.org match)")]
    ax.legend(handles=handles, loc="lower right", fontsize=8.5, frameon=True)
    ax.text(3.0, -counter[0] * 0.30, "Disjoint top-level classes (C1):\n" + "\n".join(
        ", ".join(ONTO["disjoint"][i:i + 3]) for i in range(0, len(ONTO["disjoint"]), 3)),
        fontsize=8.5, va="top", bbox=dict(boxstyle="round", fc="white", ec="#999"))


# ---------------------------------------------------------------------------
# panel 2: relations between main classes
# ---------------------------------------------------------------------------
NODES = {  # class: (x, y, group)
    "Person": (0.0, 7.2, "agent"), "Role": (0.0, 4.8, "agent"),
    "Organization": (3.4, 6.0, "agent"), "Project": (3.4, 9.0, "other"),
    "Program": (6.4, 9.0, "other"), "Webpage": (6.4, 7.2, "doc"),
    "Topic": (9.6, 9.0, "other"), "Event": (8.0, 7.6, "other"),
    "Policy": (3.4, 3.0, "doc"), "PolicyRule": (0.0, 3.0, "doc"), "Law": (0.0, 0.8, "doc"),
    "Place": (6.4, 3.6, "place"),
    "VRTour": (9.6, -0.6, "vr"), "VRPanorama": (9.6, 1.8, "vr"), "VRTag": (9.6, 4.4, "vr"),
    "Signage": (6.4, 0.6, "doc"),
}
EDGES = [  # (from, to, label, curvature, inferred?)
    ("Person", "Organization", "memberOf / hasMember\ndirects (→ResearchCenter)", 0.18, False),
    ("Person", "Organization", "affiliatedWith (R3)", -0.18, True),
    ("Role", "Organization", "roleIn", 0.0, False),
    ("Role", "Policy", "approves", 0.0, False),
    ("Organization", "Place", "locatedIn", 0.1, False),
    ("Organization", "Webpage", "hasWebsite", -0.1, False),
    ("Organization", "Program", "offersProgram\nlinkedProgram", 0.15, False),
    ("Project", "Organization", "conductedBy\nfundedBy", 0.15, False),
    ("Project", "Topic", "hasTopic", -0.12, False),
    ("Organization", "PolicyRule", "responsibleFor", 0.2, False),
    ("Organization", "Policy", "reviews", -0.3, False),
    ("Policy", "Organization", "governs", -0.3, False),
    ("PolicyRule", "Policy", "ruleOf ⊑ partOf", 0.0, False),
    ("PolicyRule", "Law", "compliesWith", 0.0, False),
    ("VRPanorama", "VRTour", "panoramaInTour", 0.0, False),
    ("VRPanorama", "VRTag", "hasTag / tagIn (=1)", -0.2, False),
    ("VRPanorama", "Place", "panoramaOf", 0.1, False),
    ("VRPanorama", "Signage", "depicts", 0.0, False),
    ("VRTag", "Topic", "talksAbout", 0.0, False),
    ("VRTag", "Event", "talksAbout", 0.0, False),
    ("VRTag", "Organization", "talksAbout", 0.12, False),
    ("VRTag", "Policy", "talksAbout", 0.12, False),
    ("Signage", "Organization", "mentions", -0.3, False),
]
SELF = {  # self-loops written as text under the node
    "Organization": "↻ subOrganizationOf (transitive)\n↻ partnerOf (symmetric) ⊒ partnerCenterOf\n↻ memberInstitutionOf, establishedBy",
    "Place": "↻ containedInPlace (transitive)\n↻ nextTo (symmetric)",
    "VRPanorama": "↻ leadsTo (hotspot, directed)",
    "Topic": "↻ broader",
}


def draw_relations(ax):
    for a, b, label, rad, inferred in EDGES:
        (x1, y1, _), (x2, y2, _) = NODES[a], NODES[b]
        arr = FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}",
                              arrowstyle="-|>", mutation_scale=13, shrinkA=32, shrinkB=36,
                              color="#c0392b" if inferred else "#333", lw=1.1,
                              linestyle="--" if inferred else "-", zorder=1)
        ax.add_patch(arr)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        # move the label toward the arc's bulge
        dx, dy = x2 - x1, y2 - y1
        mx, my = mx + rad * dy * 0.5, my - rad * dx * 0.5   # same formula as matplotlib arc3
        ax.text(mx, my, label, fontsize=7.5, ha="center", va="center", zorder=3,
                color="#c0392b" if inferred else "#222",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for n, (x, y, grp) in NODES.items():
        ax.text(x, y, n, ha="center", va="center", fontsize=10, fontweight="bold", zorder=4,
                bbox=dict(boxstyle="round,pad=0.45", fc=GROUP_COLOR[grp], ec="#333", lw=1))
        if n in SELF:   # small marker; the loops themselves are listed in one box below
            ax.text(x, y - 0.45, "↻", ha="center", va="top", fontsize=11, zorder=4, color="#555")
    ax.text(-1.3, -0.35, "Relations inside one class (↻):\n" + "\n".join(
        f"{n}: " + SELF[n].replace("↻ ", "").replace("\n", "; ") for n in SELF),
        fontsize=8, va="top", ha="left", zorder=4, bbox=dict(boxstyle="round", fc="white", ec="#999"))
    ax.set_xlim(-1.4, 11.0)
    ax.set_ylim(-1.9, 9.8)
    ax.axis("off")
    ax.set_title(f"Object relations (domain → range): {len(ONTO['object_properties'])} properties", fontsize=13, loc="left")
    handles = [Patch(fc=GROUP_COLOR[g], ec="#333", label=l) for g, l in
               [("agent", "agents"), ("place", "places"), ("vr", "VR tour"), ("doc", "documents"), ("other", "programs / topics / events")]]
    handles += [Line2D([], [], color="#333", label="extracted relation"),
                Line2D([], [], color="#c0392b", ls="--", label="inferred only (rule)")]
    ax.legend(handles=handles, loc="upper left", fontsize=8, ncol=2)


def main():
    fig, ax = plt.subplots(figsize=(9, 13))
    draw_hierarchy(ax)
    fig.savefig(HERE / "ontology_hierarchy.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(14, 11))
    draw_relations(ax)
    fig.savefig(HERE / "ontology_relations.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(24, 13), gridspec_kw={"width_ratios": [1, 1.55]})
    draw_hierarchy(a1)
    draw_relations(a2)
    fig.suptitle("IA Building Cybersecurity Ontology", fontsize=17, x=0.02, ha="left")
    fig.savefig(HERE / "ontology_diagram.png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("[diagram] wrote ontology_hierarchy.png, ontology_relations.png, ontology_diagram.png")


if __name__ == "__main__":
    main()
