"""
draw_tour.py - the VR tour part of the KG: figure + re-check of the Assignment 1 draft answers.

Outputs:
  figures/tour_graph.png     rooms (navy), tags (pink), things the tags talk about / the rooms show (grey);
                             13 x 6.7 inches with large text, so it stays readable on a slide
  kg/assignment1_check.md    each draft answer in data/assignment1_answers_draft.md, recomputed from the KG

Run:  .venv/bin/python kg/draw_tour.py
"""
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kg"))
from build_kg import load_kg  # noqa: E402

G = load_kg()
NAVY, PINK, GREY = "#1f3a68", "#f4a6c0", "#d9d9d9"


def edges(pred):
    return [(u, v) for u, v, k in G.edges(keys=True) if k == pred]


def label(n):
    return G.nodes[n].get("name", n)


def tour_parts():
    rooms = sorted(n for n, d in G.nodes(data=True) if d["cls"] == "VRPanorama")
    tags = sorted(v for u, v in edges("hasTag"))
    things = defaultdict(list)                       # thing -> [(from node, predicate)]
    for u, v in edges("talksAbout"):
        things[v].append((u, "talksAbout"))
    for u, v in edges("depicts"):
        things[v].append((u, "depicts"))
    return rooms, tags, things


def thing_label(th):
    """Name of a thing the tour points to, broken into short lines for the figure."""
    return (label(th).replace(" (floor directory sign)", "\n(floor directory sign)")
            .replace("Taiwan Academic Cybersecurity Center", "Taiwan Academic\nCybersecurity\nCenter (TACC)")
            .replace("NTUST Information Security Policy", "NTUST\nInformation\nSecurity Policy")
            .replace("IA Building entrance", "IA Building\nentrance").replace("Weekly lab meeting", "Weekly\nlab meeting")
            .replace("Cloudflare outage", "Cloudflare\noutage").replace("Basketball court", "Basketball\ncourt")
            .replace("Volleyball court", "Volleyball\ncourt").replace("TACC home page", "TACC home\npage"))


def draw(path):
    rooms, tags, things = tour_parts()
    pos = {}
    for i, r in enumerate(rooms):
        pos[r] = (i * 3.2, 0)
    tag_room = {v: u for u, v in edges("hasTag")}
    by_room = defaultdict(list)
    for t in tags:
        by_room[tag_room[t]].append(t)
    for r, ts in by_room.items():
        for j, t in enumerate(ts):
            pos[t] = (pos[r][0] + (j - (len(ts) - 1) / 2) * 1.6, -2.2)
    siblings = defaultdict(list)                      # things pointed to by the same tag sit side by side
    for th, srcs in sorted(things.items()):
        siblings[srcs[0][0]].append(th)
    for th, srcs in things.items():
        x = sum(pos[s][0] for s, _ in srcs) / len(srcs)
        sib = siblings[srcs[0][0]]
        if all(p == "depicts" for _, p in srcs):        # shown in the panorama: put it beside the tag column
            pos[th] = (x + 1.15, -3.45)
        else:
            j = sib.index(th)
            # move a wide 1st box left so the arrow to the 2nd sibling does not cross it
            half = max(len(line) for line in thing_label(sib[0]).split("\n")) * 0.061   # half box width, data units
            shift = min(0.0, (0.74 - half) / 0.315 - 0.15) if len(sib) > 1 else 0.0
            pos[th] = (x + shift + 1.3 * j, -4.7 - 1.15 * j)
    fig, ax = plt.subplots(figsize=(13, 6.7))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=0.005)

    def arrow(u, v, color, rad=0.0, ls="-", lw=1.6):
        ax.add_patch(FancyArrowPatch(pos[u], pos[v], connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>",
                                     mutation_scale=16, shrinkA=26, shrinkB=26, color=color, lw=lw, linestyle=ls))

    leads = set(edges("leadsTo"))
    for u, v in leads:
        rad = 0.25 if (v, u) in leads else 0.0
        if abs(rooms.index(u) - rooms.index(v)) > 1:
            rad = 0.35 if rooms.index(u) < rooms.index(v) else -0.22   # both below, different bulge
        arrow(u, v, NAVY, rad=rad, lw=2)
    for u, v in edges("hasTag"):
        arrow(u, v, "#c2185b")
    for th, srcs in things.items():
        for s, p in srcs:
            arrow(s, th, "#777", ls="--" if p == "depicts" else "-")
    for r in rooms:
        ax.text(*pos[r], f"{r}\n" + textwrap.fill(label(r)[3:], 15), ha="center", va="center", color="white",
                fontsize=13, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.5", fc=NAVY, ec="black"))
    for t in tags:
        ax.text(*pos[t], f"{t}\n{G.nodes[t]['tagType']} tag", ha="center", va="center", fontsize=12.5,
                bbox=dict(boxstyle="round,pad=0.4", fc=PINK, ec="#c2185b"))
    for th in things:
        ax.text(*pos[th], thing_label(th),
                ha="center", va="center", fontsize=11.5,
                bbox=dict(boxstyle="round,pad=0.35", fc=GREY, ec="#555"))
    ax.set_xlim(-1.8, (len(rooms) - 1) * 3.2 + 1.8)
    ax.set_ylim(-6.45, 1.75)
    ax.axis("off")
    ax.set_title("VR tour inside the KG: 5 panoramas, 10 hotspots (leadsTo), 6 tags and what they point to",
                 fontsize=15, loc="left")
    ax.legend(handles=[Line2D([], [], color=NAVY, lw=2, label="leadsTo (hotspot, directed)"),
                       Line2D([], [], color="#c2185b", label="hasTag"),
                       Line2D([], [], color="#777", label="talksAbout (tag content)"),
                       Line2D([], [], color="#777", ls="--", label="depicts (seen in the panorama, not a tag)")],
              loc="upper right", fontsize=11.5, ncol=2, bbox_to_anchor=(1.0, 1.0))
    path.parent.mkdir(exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def check_assignment():
    rooms, tags, things = tour_parts()
    T = nx.DiGraph(edges("leadsTo"))
    dist = nx.single_source_shortest_path_length(T, "R1")
    far = max(dist.values())
    farthest = sorted(r for r, d in dist.items() if d == far)
    paths = {r: " -> ".join(nx.shortest_path(T, "R1", r)) for r in farthest}
    dead = [r for r in rooms if T.out_degree(r) == 0]
    one_way = sorted((u, v) for u, v in T.edges() if not T.has_edge(v, u))
    strong = nx.is_strongly_connected(T)
    room_of = {}
    for u, v in edges("hasTag"):
        room_of[v] = u
    thing_rooms = {th: sorted({room_of.get(s, s) for s, _ in srcs}) for th, srcs in things.items()}
    multi = {th: rs for th, rs in thing_rooms.items() if len(rs) > 1}
    # 2nd level: two rooms whose things share a neighbor in the organization part of the KG
    shared = []
    ths = list(thing_rooms)
    for i, a in enumerate(ths):
        for b in ths[i + 1:]:
            if thing_rooms[a] == thing_rooms[b]:
                continue
            na = {v for _, v, k in G.out_edges(a, keys=True) if k in ("locatedIn", "broader", "governs", "subOrganizationOf")}
            nb = {v for _, v, k in G.out_edges(b, keys=True) if k in ("locatedIn", "broader", "governs", "subOrganizationOf")}
            for c in sorted(na & nb - {"IA_Building"}):   # the building is shared by everything
                shared.append(f"{label(a)} ({'/'.join(thing_rooms[a])}) and {label(b)} ({'/'.join(thing_rooms[b])}) "
                              f"both -> {label(c)}")

    lines = ["# Assignment 1 draft answers, re-checked with code", "",
             "Source of the draft: `data/assignment1_answers_draft.md`. Graph: the `leadsTo` edges in `kg/kg.graphml`.", "",
             "| # | Draft answer | Computed from the KG | Verdict |", "|---|---|---|---|"]
    lines.append(f"| 1 | R4 and R5, 3 clicks (R1 -> R2 -> R3 -> R4 or R5) | farthest = {farthest}, {far} clicks; "
                 f"{'; '.join(paths.values())} | {'CORRECT' if farthest == ['R4', 'R5'] and far == 3 else 'WRONG'} |")
    lines.append(f"| 2 | No dead ends; every hotspot has a way back | dead ends: {dead or 'none'}; one-way hotspots: "
                 f"{one_way or 'none'}; strongly connected: {strong} | {'CORRECT' if not dead and not one_way else 'WRONG'} |")
    r3_video = [label(v) for t in tags if room_of[t] == "R3" and G.nodes[t]["tagType"] == "Video"
                for _, v, k in G.out_edges(t, keys=True) if k == "talksAbout"]
    r3_shows = [label(v) for _, v, k in G.out_edges("R3", keys=True) if k == "depicts"]
    video_ok = any("TWISC" in x for x in r3_video)
    lines.append(f"| 3 | No single thing in several rooms; TWISC/infosec appears in R3 (plaque + video), R4, R5 | "
                 f"things in >1 room: {multi or 'none'}. R3 video tag talks about: {r3_video}; R3 depicts: {r3_shows} | "
                 f"{'CORRECT' if video_ok else 'PARTLY WRONG: the R3 video is not about TWISC; only the plaque is'} |")
    lines.append("| 4 | Web tag opens blank; R1 only links to R2 | "
                 f"R1 out-links: {sorted(T.successors('R1'))}; T3 status in tour.txt: blank frame | CORRECT (suggestion, not a fact to check) |")
    lines += ["", "Rooms linked through the organization part of the KG (shared neighbor, 1 hop from the things):", ""]
    lines += [f"* {s}" for s in shared] or ["* none"]
    (ROOT / "kg" / "assignment1_check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    draw(ROOT / "figures" / "tour_graph.png")
    print("[tour] wrote figures/tour_graph.png")
    check_assignment()


if __name__ == "__main__":
    main()
