"""
draw_ontology.py - draws the ontology from ontology.json (no graphviz needed).

Outputs (in ontology/):
  ontology_hierarchy.png  - the is-a (subClassOf) tree in columns, colored by schema.org alignment (slide size)
  ontology_relations.png  - object relations between the main classes, domain -> range (slide size)
  ontology_diagram.png    - an overview with both panels side by side (for the docs and the demo)

The two slide figures are 13 x 6.7 inches (the shape of a 16:9 slide) with text of 11 pt or more,
so they stay readable when projected.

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


# ---------------------------------------------------------------------------
# slide versions: same content, laid out for a wide slide with large text
# ---------------------------------------------------------------------------
SLIDE_SIZE, SLIDE_DPI = (13, 6.7), 200
COLUMNS = [["Organization", "Person"], ["Role", "Place", "VRTour", "VRPanorama", "VRTag"],
           ["Document", "Program", "Project", "Topic", "Event"]]   # top classes, in ontology order


def draw_hierarchy_slide(ax):
    """The is-a tree split into 3 columns by top class; legend and disjoint note in the 4th column."""
    children = {}
    for c, d in ONTO["classes"].items():
        children.setdefault(d["parent"], []).append(c)
    assert sorted(sum(COLUMNS, [])) == sorted(children["Thing"]), "COLUMNS must list every top class"
    row_h, col_w, top = 1.0, 3.35, 0.0
    for ci, tops in enumerate(COLUMNS):
        rows = []

        def walk(n, depth):
            rows.append((n, depth))
            for k in children.get(n, []):
                walk(k, depth + 1)
        for t in tops:
            walk(t, 0)
        x0 = 0.15 + ci * col_w
        ypos = {}
        for i, (n, depth) in enumerate(rows):
            x, y = x0 + depth * 0.42, top - i * row_h
            ypos[n] = (x, y)
            parent = ONTO["classes"][n]["parent"]
            if parent in ypos:                                  # elbow line from the parent
                px, py = ypos[parent]
                ax.plot([px + 0.12, px + 0.12, x - 0.04], [py - 0.35, y, y], color="#888", lw=1.0, zorder=1)
            align = ONTO["classes"][n].get("alignment")
            kind = align[0] if align else None
            ax.text(x, y, n, ha="left", va="center", fontsize=12.5, zorder=2,
                    fontweight="bold" if depth == 0 else "normal",
                    color="white" if kind == "equivalent" else "black",
                    bbox=dict(boxstyle="round,pad=0.22", fc=ALIGN_COLOR[kind], ec="#555", lw=0.7))
    handles = [Patch(fc=ALIGN_COLOR["equivalent"], ec="#555", label="= schema.org class\n   (equivalent)"),
               Patch(fc=ALIGN_COLOR["subClassOf"], ec="#555", label="narrower than a\n   schema.org class"),
               Patch(fc=ALIGN_COLOR["closeMatch"], ec="#555", label="close match only"),
               Patch(fc=ALIGN_COLOR[None], ec="#555", label="new class\n   (no schema.org match)")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.765, 1.0), fontsize=12, frameon=True,
              labelspacing=0.9, title="Color = reuse", title_fontsize=12.5)
    ax.text(0.15 + 3 * col_w + 0.05, -9.6, "The 12 top classes (bold) are\nsubclasses of Thing and are\n"
            "disjoint (C1): nothing can be\nboth a Person and a Place.",
            fontsize=12, va="top", ha="left", bbox=dict(boxstyle="round", fc="white", ec="#999"))
    ax.set_xlim(0, 13.3)
    ax.set_ylim(-15.7, 0.7)
    ax.axis("off")
    ax.set_title(f"Class hierarchy (is-a): {len(ONTO['classes'])} classes under 12 top classes",
                 fontsize=15, loc="left")


SLIDE_NODES = {  # class: (x, y, group) for the wide layout
    "Project": (3.6, 5.8, "other"), "Program": (7.0, 5.8, "other"), "Topic": (11.8, 5.8, "other"),
    "Person": (0.6, 4.9, "agent"), "Webpage": (7.0, 4.6, "doc"), "Event": (9.6, 4.7, "other"),
    "Organization": (3.6, 3.6, "agent"), "VRTag": (11.8, 3.6, "vr"),
    "Role": (0.6, 2.5, "agent"), "Place": (7.0, 2.5, "place"),
    "PolicyRule": (0.6, 1.1, "doc"), "Policy": (3.6, 1.1, "doc"), "VRPanorama": (11.8, 1.6, "vr"),
    "Law": (0.6, -0.1, "doc"), "Signage": (7.0, 0.2, "doc"), "VRTour": (11.8, -0.1, "vr"),
}
SLIDE_RAD = {("Person", "Organization", "affiliatedWith (R3)"): -0.12,
             ("Person", "Organization", "memberOf / hasMember\ndirects (→ResearchCenter)"): 0.12,
             ("Project", "Topic"): -0.1, ("VRTag", "Organization"): 0.04, ("VRTag", "Policy"): -0.12,
             ("Signage", "Organization"): 0.12, ("Organization", "PolicyRule"): 0.12,
             ("Organization", "Program"): 0.0, ("Organization", "Webpage"): 0.0, ("VRTag", "Event"): 0.0,
             ("VRPanorama", "VRTag"): 0.0, ("Organization", "Place"): 0.0}
LABEL_DY = {"memberOf / hasMember\ndirects (→ResearchCenter)": -0.38, "affiliatedWith (R3)": 0.22}
LABEL_SIDE = {("PolicyRule", "Law"): 0.12, ("VRPanorama", "VRTour"): -0.12, ("VRPanorama", "VRTag"): 0.12,
              ("VRTag", "Topic"): -0.12, ("Project", "Organization"): 0.12}   # vertical arrows: label beside the line
LABEL_AT = {("Project", "Topic"): 0.3, ("VRTag", "Organization"): 0.62, ("VRTag", "Policy"): 0.45,
            ("Person", "Organization", "memberOf / hasMember\ndirects (→ResearchCenter)"): 0.28,
            ("Person", "Organization", "affiliatedWith (R3)"): 0.55,
            ("Signage", "Organization"): 0.3, ("Organization", "Place"): 0.55, ("Organization", "Webpage"): 0.62,
            ("Organization", "Program"): 0.6, ("Organization", "PolicyRule"): 0.45, ("VRPanorama", "Signage"): 0.45,
            ("VRPanorama", "Place"): 0.45}


XLIM, YLIM = (-0.45, 12.95), (-2.75, 6.45)


def to_pt(ax, dx, dy):
    """Data-unit offset -> points on the page."""
    w_pt = ax.figure.get_figwidth() * 72 * ax.get_position().width
    h_pt = ax.figure.get_figheight() * 72 * ax.get_position().height
    return dx * w_pt / (XLIM[1] - XLIM[0]), dy * h_pt / (YLIM[1] - YLIM[0])


def arc_ends(ax, dx, dy, rad):
    """Directions (in points) in which an arc3 arrow leaves its start and enters its end."""
    px, py = to_pt(ax, dx, dy)
    cx, cy = px / 2 + rad * py, py / 2 - rad * px          # control point, as in matplotlib's arc3
    return (cx, cy), (px - cx, py - cy)


def edge_gap(n, px, py):
    """Points from a node's centre to its box edge along direction (px, py), so arrows touch the box."""
    length = (px ** 2 + py ** 2) ** 0.5 or 1
    half_w = len(n + (" ↻" if n in SELF else "")) * 13 * 0.62 / 2 + 8     # 13 pt bold label + padding
    half_h = 11                                                     # measured: box is ~22 pt tall
    return min(half_w / (abs(px) / length or 1e-9), half_h / (abs(py) / length or 1e-9)) + 3


def draw_relations_slide(ax):
    """Same nodes and edges as draw_relations(), laid out wide; loops and legend in a strip at the bottom."""
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    for a, b, label, rad, inferred in EDGES:
        rad = SLIDE_RAD.get((a, b, label), SLIDE_RAD.get((a, b), rad))
        (x1, y1, _), (x2, y2, _) = SLIDE_NODES[a], SLIDE_NODES[b]
        start_dir, end_dir = arc_ends(ax, x2 - x1, y2 - y1, rad)
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>",
                                     mutation_scale=16, shrinkA=edge_gap(a, *start_dir),
                                     shrinkB=edge_gap(b, *end_dir),
                                     color="#c0392b" if inferred else "#333", lw=1.4,
                                     linestyle="--" if inferred else "-", zorder=1))
        t = LABEL_AT.get((a, b, label), LABEL_AT.get((a, b), 0.5))                    # where along the arc the label sits
        dx, dy = x2 - x1, y2 - y1
        bulge = 4 * t * (1 - t)                          # quadratic arc: full bulge at the middle
        mx, my = x1 + t * dx + bulge * rad * dy * 0.5, y1 + t * dy - bulge * rad * dx * 0.5
        side = LABEL_SIDE.get((a, b), 0)
        if (a, b) == ("VRPanorama", "VRTag"):
            label = label.replace(" / ", " /\n")             # narrow enough to sit right of the arrow
        my += LABEL_DY.get(label, 0)
        ax.text(mx + side, my, label, fontsize=11, va="center", zorder=3,
                ha="center" if not side else ("left" if side > 0 else "right"),
                color="#c0392b" if inferred else "#222",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
    for n, (x, y, grp) in SLIDE_NODES.items():
        ax.text(x, y, n + (" ↻" if n in SELF else ""), ha="center", va="center", fontsize=13, fontweight="bold",
                zorder=4, bbox=dict(boxstyle="round,pad=0.4", fc=GROUP_COLOR[grp], ec="#333", lw=1))
    loops = [f"{n}: " + SELF[n].replace("↻ ", "").replace("\n", "; ") for n in SELF]
    loops[0] = loops[0].replace("; memberInstitutionOf", ";\n      memberInstitutionOf")
    ax.text(-0.35, -0.75, "↻ = relations inside one class\n" + "\n".join(loops), fontsize=11, va="top", ha="left",
            zorder=4, bbox=dict(boxstyle="round", fc="white", ec="#999"))
    handles = [Patch(fc=GROUP_COLOR[g], ec="#333", label=l) for g, l in
               [("agent", "agents"), ("place", "places"), ("vr", "VR tour"), ("doc", "documents"),
                ("other", "programs / topics / events")]]
    handles += [Line2D([], [], color="#333", label="extracted relation"),
                Line2D([], [], color="#c0392b", ls="--", label="inferred only (rule)")]
    ax.legend(handles=handles, loc="lower right", fontsize=11, ncol=2, bbox_to_anchor=(1.0, 0.0))
    ax.axis("off")
    ax.set_title(f"Object relations (domain → range): {len(ONTO['object_properties'])} properties",
                 fontsize=15, loc="left")


def main():
    fig, ax = plt.subplots(figsize=SLIDE_SIZE)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.01)
    draw_hierarchy_slide(ax)
    fig.savefig(HERE / "ontology_hierarchy.png", dpi=SLIDE_DPI)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=SLIDE_SIZE)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.01)
    draw_relations_slide(ax)
    fig.savefig(HERE / "ontology_relations.png", dpi=SLIDE_DPI)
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
