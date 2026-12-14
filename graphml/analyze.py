"""
analyze.py - PHASE 4: graph machine learning on the knowledge graph (kg/kg.graphml).

What it does
 1. Builds the ANALYSIS GRAPH: undirected, simple graph of the ASSERTED facts only
    (method = extraction or rule). Inferred edges are left out because they only repeat asserted facts
    (e.g. hasMember is the inverse of memberOf) and would double-count structure.
    The 24 `broader -> Cybersecurity` edges are also left out: one keyword rule hangs every topic under
    Cybersecurity, which would make an artificial hub. (A sensitivity check WITH them is printed.)
 2. Degree centrality and betweenness centrality (NetworkX).
 3. Louvain community detection (NetworkX louvain_communities, seed 42) + modularity, and a stability
    check over 10 seeds.
 4. BRIDGE analysis between the two halves of the project: VR tour nodes (VRTour, VRPanorama, VRTag)
    and organization nodes (Organization, Person). Uses betweenness restricted to VR -> organization
    shortest paths, lists the edges that cross from the VR part into the rest, and tests what happens
    when the top bridge is removed.
 5. Writes graphml/analysis.md, graphml/centrality.csv, graphml/communities.csv, figures/graph_ml.png (overview)
    and figures/graph_ml_network.png + graph_ml_top10.png (the two parts at slide size).

Run:  .venv/bin/python graphml/analyze.py
"""
import csv
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kg"))
from build_kg import load_kg  # noqa: E402

OUT = ROOT / "graphml"
FIG = ROOT / "figures"
SEED = 42
VR = {"VRTour", "VRPanorama", "VRTag"}
ORG = {"Organization", "Person"}
TOP = ["Person", "Organization", "Role", "Place", "VRTour", "VRPanorama", "VRTag", "Document",
       "Program", "Project", "Topic", "Event"]                    # top-level ontology classes
# categorical palette (dataviz skill reference palette, fixed order, light mode); grey = folded "Other"
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OTHER = "#b8b8b8"
TEXT, TEXT2 = "#1f1f1f", "#6b6b6b"


def top_class(G, n):
    cs = G.nodes[n].get("classes", "").split("|")
    for c in TOP:
        if c in cs:
            return "VR" if c in VR else c
    return G.nodes[n].get("cls", "?")


def is_part(G, n, part):
    return bool(part & set(G.nodes[n].get("classes", "").split("|")))


def analysis_graph(G, keep_broader=False):
    H = nx.Graph()
    H.add_nodes_from(G.nodes(data=True))
    for u, v, k, d in G.edges(keys=True, data=True):
        if d.get("method") == "inferred" or (k == "broader" and not keep_broader) or u == v:
            continue
        if H.has_edge(u, v):
            H.edges[u, v]["rels"].append(k)
        else:
            H.add_edge(u, v, rels=[k], method=d.get("method"), source=d.get("source"))
    return H


def main():
    G = load_kg()
    H = analysis_graph(G)
    n, m = H.number_of_nodes(), H.number_of_edges()
    print(f"Analysis graph: {n} nodes, {m} edges (asserted facts, undirected), "
          f"density {nx.density(H):.4f}, connected components {nx.number_connected_components(H)}")

    # ---------------------------------------------------------------- 2. centrality
    deg = nx.degree_centrality(H)
    btw = nx.betweenness_centrality(H, normalized=True)
    top_deg = sorted(deg, key=lambda x: -deg[x])[:10]
    top_btw = sorted(btw, key=lambda x: -btw[x])[:10]
    print("\nTop 10 degree:      " + ", ".join(f"{x} ({H.degree(x)})" for x in top_deg))
    print("Top 10 betweenness: " + ", ".join(f"{x} ({btw[x]:.3f})" for x in top_btw))

    Hb = analysis_graph(G, keep_broader=True)
    btw_b = nx.betweenness_centrality(Hb, normalized=True)
    top_btw_b = sorted(btw_b, key=lambda x: -btw_b[x])[:5]
    print("Sensitivity (WITH the 24 rule-made broader edges): top betweenness = "
          + ", ".join(f"{x} ({btw_b[x]:.3f})" for x in top_btw_b))

    # ---------------------------------------------------------------- 3. Louvain
    comms = nx.community.louvain_communities(H, seed=SEED)
    comms = sorted(comms, key=lambda c: -len(c))
    Q = nx.community.modularity(H, comms)
    comm_of = {x: i for i, c in enumerate(comms) for x in c}
    stab = []
    for s in range(10):
        cs = nx.community.louvain_communities(H, seed=s)
        stab.append((len(cs), nx.community.modularity(H, cs)))
    # how often do pairs that are together with seed 42 stay together with other seeds? (pair agreement)
    agree = []
    pairs = [(a, b) for a, b in combinations(sorted(H.nodes), 2)]
    for s in range(10):
        cm = {x: i for i, c in enumerate(nx.community.louvain_communities(H, seed=s)) for x in c}
        agree.append(sum((comm_of[a] == comm_of[b]) == (cm[a] == cm[b]) for a, b in pairs) / len(pairs))
    print(f"\nLouvain (seed {SEED}): {len(comms)} communities, modularity Q = {Q:.3f}")
    print(f"  stability over seeds 0-9: {min(s[0] for s in stab)}-{max(s[0] for s in stab)} communities, "
          f"Q {min(s[1] for s in stab):.3f}-{max(s[1] for s in stab):.3f}, "
          f"pair agreement with seed {SEED}: {min(agree):.1%}-{max(agree):.1%}")
    comm_rows = []
    for i, c in enumerate(comms):
        hub = max(sorted(c), key=lambda x: H.degree(x))   # ties -> alphabetical first
        mix = sorted(Counter(top_class(H, x) for x in sorted(c)).items(), key=lambda kv: (-kv[1], kv[0]))  # ties -> by name
        comm_rows.append({"community": i, "size": len(c), "hub": hub,
                          "classes": ", ".join(f"{k} {v}" for k, v in mix),
                          "members": " ".join(sorted(c))})
        print(f"  C{i}: {len(c):>2} nodes, hub {hub:<20} classes: {comm_rows[-1]['classes']}")

    # ---------------------------------------------------------------- 4. bridge VR <-> organizations
    vr = [x for x in H if is_part(H, x, VR)]
    org = [x for x in H if is_part(H, x, ORG)]
    sub = nx.betweenness_centrality_subset(H, sources=vr, targets=org, normalized=False)
    total_pairs = sum(1 for a in vr for b in org if nx.has_path(H, a, b))
    bridges = sorted((x for x in sub if x not in vr and sub[x] > 0), key=lambda x: -sub[x])[:8]
    # each VR->org pair contributes 0.5 per direction in undirected subset betweenness: share = 2*score/pairs
    share = {x: 2 * sub[x] / total_pairs for x in bridges}
    crossing = []
    for u, v, d in H.edges(data=True):
        a, b = (u, v) if is_part(H, u, VR) else (v, u)
        if is_part(H, a, VR) and not is_part(H, b, VR):
            crossing.append((a, "/".join(d["rels"]), b, d["source"], d["method"]))
    crossing.sort()
    print(f"\nVR part: {len(vr)} nodes; organization part: {len(org)} nodes; {total_pairs} VR->org pairs")
    print("Edges that leave the VR part:")
    for a, r, b, s, meth in crossing:
        print(f"  {a} -{r}- {b}   [{s}; {meth}]")
    print("Top bridges (share of VR->org shortest paths that pass through the node):")
    for x in bridges:
        print(f"  {x:<22} {share[x]:.1%}   ({top_class(H, x)}, community C{comm_of[x]})")

    def mean_dist(graph):
        ds = []
        unreachable = 0
        for a in vr:
            if a not in graph:
                continue
            L = nx.single_source_shortest_path_length(graph, a)
            for b in org:
                if b not in graph:          # the removed node itself does not count as unreachable
                    continue
                if b in L:
                    ds.append(L[b])
                else:
                    unreachable += 1
        return sum(ds) / len(ds), unreachable

    base_d, _ = mean_dist(H)
    removal = []
    for x in bridges[:3]:
        H2 = H.copy()
        H2.remove_node(x)
        d2, un = mean_dist(H2)
        lost = sorted(y for c in nx.connected_components(H2) if vr[0] not in c for y in c if y in org)
        removal.append((x, d2, un, lost))
        print(f"  remove {x}: mean VR->org distance {base_d:.2f} -> {d2:.2f}, unreachable pairs {un}"
              + (f" (cut off: {', '.join(lost)})" if lost else ""))

    # ---------------------------------------------------------------- 5. outputs
    with open(OUT / "centrality.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["node", "class", "name", "degree", "degree_centrality", "betweenness",
                    "vr_to_org_bridge_share", "community"])
        for x in sorted(H, key=lambda x: -btw[x]):
            w.writerow([x, H.nodes[x].get("cls"), H.nodes[x].get("name", ""), H.degree(x), f"{deg[x]:.4f}",
                        f"{btw[x]:.4f}", f"{2 * sub.get(x, 0) / total_pairs:.4f}" if x not in vr else "",
                        comm_of[x]])
    with open(OUT / "communities.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comm_rows[0]))
        w.writeheader()
        w.writerows(comm_rows)
    draw(H, comms, comm_of, btw, deg, top_deg, top_btw, bridges, vr)
    write_md(H, n, m, deg, btw, top_deg, top_btw, btw_b, top_btw_b, comms, comm_rows, Q, stab, agree,
             vr, org, total_pairs, crossing, bridges, share, base_d, removal, comm_of)
    print("\nWrote graphml/analysis.md, graphml/centrality.csv, graphml/communities.csv, figures/graph_ml.png")


# label nudges where two names or a community tag would overlap: node -> (dx, dy in points, ha)
LABEL_OFFSET = {"TACC": (10, 14, "left"), "DeptIM": (-10, -18, "right"), "IA_Building": (-10, -18, "right"),
                "IA_FloorDirectory": (12, 8, "left")}
COMM_NUDGE = {4: (-0.1, 0.11), 5: (0.11, 0.0)}          # community label -> shift in layout units


def draw_network(ax, H, pos, comms, colored, color, btw, vr, label, fs, node_scale=1.0, legend_out=False):
    """Network colored by community (+ community labels as a second cue), node size = betweenness."""
    ax.set_axis_off()
    nx.draw_networkx_edges(H, pos, ax=ax, edge_color="#d6d6d6", width=0.7)
    sizes = [(30 + 2600 * btw[x]) * node_scale for x in H]
    nx.draw_networkx_nodes(H, pos, ax=ax, node_color=[color[x] for x in H], node_size=sizes,
                           edgecolors="white", linewidths=1.2)
    nx.draw_networkx_nodes(H, pos, nodelist=vr, ax=ax, node_color="none",
                           node_size=[sizes[list(H).index(x)] + 60 * node_scale for x in vr],
                           edgecolors=TEXT, linewidths=1.0, node_shape="s")
    for x in sorted(label):
        dx, dy, ha = LABEL_OFFSET.get(x, (6, 6, "left"))
        ax.annotate(x, pos[x], xytext=(dx, dy), textcoords="offset points", fontsize=fs["node"], color=TEXT, ha=ha,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    for i in sorted(colored):                     # community name at its centroid (identity not by color alone)
        xs = [pos[x][0] for x in comms[i]]
        ys = [pos[x][1] for x in comms[i]]
        nx_, ny_ = COMM_NUDGE.get(i, (0.0, 0.0))
        ax.text(sum(xs) / len(xs) + nx_, sum(ys) / len(ys) - 0.06 + ny_, f"C{i}", fontsize=fs["comm"], weight="bold",
                color=PALETTE[i], ha="center", path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    handles = [plt.Line2D([], [], marker="o", ls="", ms=fs["marker"], mfc=PALETTE[i], mec="white",
                          label=f"C{i} ({len(comms[i])} nodes, hub {max(sorted(comms[i]), key=H.degree)})")
               for i in sorted(colored)]
    handles.append(plt.Line2D([], [], marker="o", ls="", ms=fs["marker"], mfc=OTHER, mec="white",
                              label="other small communities"))
    handles.append(plt.Line2D([], [], marker="s", ls="", ms=fs["marker"], mfc="none", mec=TEXT,
                              label="VR tour node (outlined)"))
    where = dict(loc="upper left", bbox_to_anchor=(1.0, 1.0)) if legend_out else \
        dict(loc="upper left", bbox_to_anchor=(0.0, 0.97))
    ax.legend(handles=handles, fontsize=fs["legend"], frameon=False, title="Louvain community",
              title_fontsize=fs["legend"] + 0.5, labelspacing=0.8 if legend_out else 0.5, **where)
    ax.set_title("Knowledge graph (asserted facts): Louvain communities, node size = betweenness",
                 fontsize=fs["title"], color=TEXT, loc="left")


def draw_bars(axes, H, btw, top_deg, top_btw, fs):
    """Top-10 degree and top-10 betweenness, one bar chart per axis."""
    for a, (vals, top, title, fmt) in zip(axes, [
            ({x: H.degree(x) for x in H}, top_deg, "Top 10 by degree (number of neighbours)", "{:.0f}"),
            (btw, top_btw, "Top 10 by betweenness centrality", "{:.3f}")]):
        names = top[::-1]
        a.barh(range(len(names)), [vals[x] for x in names], color="#257de0", height=0.62)
        a.set_yticks(range(len(names)))
        a.set_yticklabels(names, fontsize=fs["tick"], color=TEXT)
        for k, x in enumerate(names):
            a.text(vals[x], k, " " + fmt.format(vals[x]), va="center", fontsize=fs["value"], color=TEXT2)
        a.set_title(title, fontsize=fs["title"], color=TEXT, loc="left")
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            a.spines[side].set_color("#c8c8c8")
        a.tick_params(axis="x", colors=TEXT2, labelsize=fs["value"])
        a.set_xlim(0, max(vals[x] for x in names) * 1.18)


def draw(H, comms, comm_of, btw, deg, top_deg, top_btw, bridges, vr):
    """figures/graph_ml.png: overview with the network on the left and both bar charts on the right (docs).
    figures/graph_ml_network.png and graph_ml_top10.png: the same two parts, one per file, 13 x 6.7 inches
    with large text for the slides."""
    colored = {i for i, c in enumerate(comms) if len(c) >= 5 and i < len(PALETTE)}
    color = {x: PALETTE[comm_of[x]] if comm_of[x] in colored else OTHER for x in H}
    pos = nx.spring_layout(H, seed=7, k=0.32, iterations=200)
    label = set(top_btw[:8]) | set(bridges[:3]) | {"R1", "R3"}
    FIG.mkdir(exist_ok=True)

    small = dict(node=8.5, comm=13, marker=9, legend=8.5, title=12, tick=8.5, value=8)
    fig = plt.figure(figsize=(17, 9.5), facecolor="white")
    draw_network(fig.add_axes([0.01, 0.04, 0.6, 0.9]), H, pos, comms, colored, color, btw, vr, label, small)
    draw_bars([fig.add_axes([0.71, 0.55 - 0.48 * j, 0.27, 0.36]) for j in range(2)], H, btw, top_deg, top_btw,
              dict(small, title=10.5))
    fig.savefig(FIG / "graph_ml.png", dpi=150)
    plt.close(fig)

    big = dict(node=11.5, comm=17, marker=12, legend=12, title=15, tick=13, value=12)
    fig = plt.figure(figsize=(13, 6.7), facecolor="white")
    draw_network(fig.add_axes([0.005, 0.0, 0.64, 0.93]), H, pos, comms, colored, color, btw, vr, label, big,
                 node_scale=1.2, legend_out=True)
    fig.savefig(FIG / "graph_ml_network.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 6.7), facecolor="white")
    fig.subplots_adjust(left=0.165, right=0.985, top=0.92, bottom=0.07, wspace=0.62)
    draw_bars(axes, H, btw, top_deg, top_btw, big)
    fig.savefig(FIG / "graph_ml_top10.png", dpi=200)
    plt.close(fig)


def write_md(H, n, m, deg, btw, top_deg, top_btw, btw_b, top_btw_b, comms, comm_rows, Q, stab, agree,
             vr, org, total_pairs, crossing, bridges, share, base_d, removal, comm_of):
    nm = lambda x: H.nodes[x].get("name", x)  # noqa: E731
    L = ["# Graph ML: centrality and communities", "",
         "Generated by `graphml/analyze.py` (numbers) - the *Insight* and *Limitations* text was written after "
         "reading these numbers. Figure: `figures/graph_ml.png`.", "",
         "## Analysis graph", "",
         f"* {n} nodes, {m} undirected edges, density {nx.density(H):.4f}, 1 connected component.",
         "* Only **asserted** facts (method `extraction` or `rule`). The 144 inferred edges are left out because they "
         "repeat asserted facts (inverse, transitive and chain rules) and would count the same structure twice.",
         "* The 24 rule-made `broader -> Cybersecurity` edges are left out: one keyword rule hangs every topic under "
         f"Cybersecurity, which makes an artificial hub. With them, the top betweenness node would be "
         f"`{top_btw_b[0]}` ({btw_b[top_btw_b[0]]:.3f}) - a product of our rule, not of the data.", "",
         "## Centrality", "",
         "| Rank | Degree | | Betweenness | |", "|---|---|---|---|---|"]
    for i in range(10):
        a, b = top_deg[i], top_btw[i]
        L.append(f"| {i + 1} | `{a}` {nm(a)} | {H.degree(a)} | `{b}` {nm(b)} | {btw[b]:.3f} |")
    L += ["", "*Degree* = how many different neighbours a node has. *Betweenness* = how often a node lies on the "
          "shortest path between two other nodes (a 'bridge' score).", "",
          "## Louvain communities", "",
          f"Seed {SEED}: **{len(comms)} communities, modularity Q = {Q:.3f}**. Stability over seeds 0-9: "
          f"{min(s[0] for s in stab)}-{max(s[0] for s in stab)} communities, Q {min(s[1] for s in stab):.3f}-"
          f"{max(s[1] for s in stab):.3f}; {min(agree):.0%}-{max(agree):.0%} of node pairs get the same "
          "'together / apart' decision as with seed 42.", "",
          "| Community | Size | Hub (highest degree) | Node classes |", "|---|---|---|---|"]
    for r in comm_rows:
        L.append(f"| C{r['community']} | {r['size']} | `{r['hub']}` {nm(r['hub'])} | {r['classes']} |")
    L += ["", "Full member lists: `graphml/communities.csv`.", "",
          "## Bridge between the VR tour and the organizations", "",
          f"VR part = {len(vr)} nodes (tour, panoramas, tags); organization part = {len(org)} nodes "
          f"(organizations and persons); {total_pairs} VR -> organization node pairs.", "",
          "Edges that leave the VR part (everything else is inside the tour):", "",
          "| VR node | relation | to | source | method |", "|---|---|---|---|---|"]
    for a, r, b, s, meth in crossing:
        L.append(f"| `{a}` | {r} | `{b}` {nm(b)} | {s} | {meth} |")
    L += ["", "Share of VR -> organization shortest paths that pass through a node (subset betweenness; ties "
          "are split between equal paths):", "",
          "| Node | Share | Class | Community |", "|---|---|---|---|"]
    for x in bridges:
        L.append(f"| `{x}` {nm(x)} | {share[x]:.0%} | {top_class(H, x)} | C{comm_of[x]} |")
    L += ["", f"Removal test (mean shortest-path distance from VR nodes to organization nodes, now {base_d:.2f}):", ""]
    for x, d2, un, lost in removal:
        L.append(f"* without `{x}`: {d2:.2f} hops" + (f"; cut off from the tour: {', '.join(f'`{y}` {nm(y)}' for y in lost)}"
                                                    if lost else "; nothing disconnected"))
    L += ["", "<!-- HAND-WRITTEN -->", ""]
    path = OUT / "analysis.md"
    old = path.read_text() if path.exists() else ""
    hand = old.split("<!-- HAND-WRITTEN -->", 1)[1].lstrip("\n") if "<!-- HAND-WRITTEN -->" in old else \
        "## Insight\n\n(to be written after reading the numbers)\n"
    path.write_text("\n".join(L) + hand)


if __name__ == "__main__":
    main()
