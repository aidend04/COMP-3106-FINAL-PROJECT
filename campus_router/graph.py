import json
import math
from pathlib import Path

import networkx as nx

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "campus.json"


def distance_m(G, u, v):
    raise NotImplementedError


def load_graph(path=DATA_FILE):
    raise NotImplementedError


def without_stairs(G):
    raise NotImplementedError
