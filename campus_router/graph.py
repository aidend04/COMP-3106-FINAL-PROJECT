import json
import math
from pathlib import Path

import networkx as nx

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "campus.json"


def distance_m(G, u, v):
    """Straight-line distance between nodes u and v, in metres.

    Returns a float: the pixel distance between (x, y) of u and v, times
    G.graph["metres_per_pixel"].
    """
    # Node positions are pixel coordinates on the campus map image.
    x1, y1 = G.nodes[u]["x"], G.nodes[u]["y"]
    x2, y2 = G.nodes[v]["x"], G.nodes[v]["y"]
    # Euclidean (straight-line) distance in pixels, scaled to metres. This is also
    # the A* heuristic, and it never overestimates: no edge is shorter than the
    # straight line between its ends.
    pixel_distance = math.dist((x1, y1), (x2, y2))
    return pixel_distance * G.graph["metres_per_pixel"]


def load_graph(path=DATA_FILE):
    """Load campus.json (or another file in the same format) into a graph.

    Returns an nx.Graph with:
      - G.graph["image"]: full path to the background map (the file's "image" is
        relative to the JSON file's folder)
      - G.graph["metres_per_pixel"]: float
      - each node (keyed by its "id"): attributes "name", "x", "y"
      - each edge: attributes "type" ("tunnel" or "outdoor"), "tunnel" (letter or
        None), "stairs" (0 or 1), and "length" (metres, from distance_m; it is not
        stored in the file)

    Raises ValueError if an edge names a node id that isn't in "nodes".
    """
    # Accept a str or a Path. Always read as UTF-8: Windows defaults to cp1252.
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))

    G = nx.Graph()
    # The image path in the file is relative to the JSON file's folder, so this
    # works no matter which folder the program is run from.
    G.graph["image"] = path.parent / data["image"]
    # Metres per map pixel, fitted from real building coordinates (see README).
    G.graph["metres_per_pixel"] = data["metres_per_pixel"]

    for n in data["nodes"]:
        G.add_node(n["id"], name=n["name"], x=n["x"], y=n["y"])

    for e in data["edges"]:
        # Check both ends exist before add_edge. networkx would otherwise quietly
        # create a node with no x/y, and distance_m would fail later with a KeyError.
        for node_id in (e["from"], e["to"]):
            if node_id not in G:
                raise ValueError(
                    f"edge {e['from']}-{e['to']} uses unknown node {node_id!r}"
                )
        G.add_edge(
            e["from"],
            e["to"],
            type=e["type"],
            tunnel=e.get("tunnel"),  # outdoor edges have no "tunnel" key -> None
            stairs=e.get("stairs", 0),
            length=distance_m(G, e["from"], e["to"]),  # not stored in the file
        )
    return G


def without_stairs(G):
    """Graph for accessible mode.

    Returns a new nx.Graph: a copy of G with every edge that has stairs > 0
    removed. All nodes are kept, and G itself is not changed.
    """
    # Copy first so the full graph stays usable for normal mode.
    H = G.copy()
    # Collect the stair edges before removing them: removing edges while looping
    # over H.edges raises "dictionary changed size during iteration".
    stair_edges = [(u, v) for u, v, d in H.edges(data=True) if d["stairs"] > 0]
    H.remove_edges_from(stair_edges)
    return H
