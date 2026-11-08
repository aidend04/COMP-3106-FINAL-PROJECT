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
    raise NotImplementedError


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
    raise NotImplementedError


def without_stairs(G):
    """Graph for accessible mode.

    Returns a new nx.Graph: a copy of G with every edge that has stairs > 0
    removed. All nodes are kept, and G itself is not changed.
    """
    raise NotImplementedError
