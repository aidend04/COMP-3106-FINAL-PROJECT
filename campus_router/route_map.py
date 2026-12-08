import matplotlib.pyplot as plt


def edge_colour(edge):
    """Return (kind, colour) for one edge's attribute dict, for the line and its legend.

    Stairs are checked first: a stair edge is also outdoor or tunnel, and the stairs are
    what the reader needs to see. Not red: campus_map.png already draws the tunnels in red.
    """
    if edge["stairs"] > 0:
        return "stairs", "purple"
    if edge["type"] == "tunnel":
        return "tunnel", "orange"
    return "outdoor", "green"


def draw_route(G, path, out_file=None):
    """Draw path (a list of node ids) over the map image G.graph["image"].

    Saves the picture to out_file if one is given; otherwise shows it in a
    window (plt.show()).

    Returns None.
    """
    img = plt.imread(G.graph["image"])
    plt.imshow(img)

    drawn = set()

    # Colour each step by kind (outdoor, tunnel or stairs), and label each kind once.
    for u, v in zip(path, path[1:]):
        edge_type, color = edge_colour(G[u][v])
        plt.plot(
            [G.nodes[u]["x"], G.nodes[v]["x"]],
            [G.nodes[u]["y"], G.nodes[v]["y"]],
            color=color,
            linewidth=3,
            marker="o",
            label=edge_type if edge_type not in drawn else None,
        )
        plt.axis("off")
        drawn.add(edge_type)

    start, end = path[0], path[-1]

    plt.annotate(G.nodes[start]["name"], (G.nodes[start]["x"], G.nodes[start]["y"]))
    plt.annotate(G.nodes[end]["name"], (G.nodes[end]["x"], G.nodes[end]["y"]))

    plt.legend()
    if out_file is None:
        plt.show()
    else:
        plt.savefig(out_file, bbox_inches="tight")

    plt.close()


def draw_graph(G, out_file):
    """Draw the whole campus graph over the map image and save it to out_file.

    Every edge is coloured like draw_route (outdoor, tunnel, stairs), every node is a
    small dot, and the 18 buildings are labelled with their codes. Returns None.
    """
    plt.imshow(plt.imread(G.graph["image"]))
    drawn = set()
    for u, v, edge in G.edges(data=True):
        kind, colour = edge_colour(edge)
        plt.plot(
            [G.nodes[u]["x"], G.nodes[v]["x"]],
            [G.nodes[u]["y"], G.nodes[v]["y"]],
            color=colour,
            linewidth=1.5,
            label=kind if kind not in drawn else None,
        )
        drawn.add(kind)
    plt.scatter(
        [G.nodes[n]["x"] for n in G.nodes()],
        [G.nodes[n]["y"] for n in G.nodes()],
        s=6,
        color="black",
    )
    # Label the buildings only. Junction ids start with "J".
    for n in G.nodes():
        if not n.startswith("J"):
            plt.annotate(n, (G.nodes[n]["x"], G.nodes[n]["y"]), fontweight="bold", fontsize=7)
    plt.axis("off")
    plt.legend()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()