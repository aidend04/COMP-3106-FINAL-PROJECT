import argparse
import sys

from campus_router import fuzzy, weather
from campus_router.graph import load_graph, without_stairs
from campus_router.route_map import draw_route
from campus_router.search import a_star, dijkstra, summarize


def directions(G, path):
    """Written step-by-step directions for path (a list of node ids).

    Returns a list of strings, one per step. Consecutive edges of the same kind
    (same tunnel, or outdoors) merge into one step, and a new step starts at
    each building and each run of stairs.
    """
    raise NotImplementedError


def main(argv=None):
    """Command line: parse arguments, plan the route, print it and draw it.

    argv: list of argument strings (None means sys.argv[1:]).

    Returns an int exit code: 0 on success, 1 if no allowed route exists or a
    building code is unknown.
    """
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
