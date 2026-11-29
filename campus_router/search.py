import heapq
import math

from .graph import distance_m


def straight_line(G, goal):
    """The A* heuristic for a given goal.

    Returns a function h(node) -> float: the straight-line distance in metres
    from node to goal (distance_m). It never overestimates, because every edge
    weight is length * penalty with penalty >= 1.
    """
    # Keep the same graph and destination for every estimate.
    def distance_to_goal(node):
        return distance_m(G, node, goal)

    return distance_to_goal


def a_star(G, start, goal, weight, heuristic=None):
    """A* search from start to goal.

    weight(u, v, edge) -> float gives an edge's cost (edge is its attribute
    dict). heuristic(node) -> float defaults to straight_line(G, goal).

    Returns a tuple (path, cost, nodes_expanded):
      - path: list of node ids from start to goal (inclusive), or None if no
        route exists
      - cost: float, the total weight of path (math.inf if there's no route)
      - nodes_expanded: int, how many nodes were taken off the frontier
    If start == goal, returns ([start], 0, ...).
    """
    raise NotImplementedError


def dijkstra(G, start, goal, weight):
    """Dijkstra's algorithm: A* with a heuristic of 0.

    Returns the same (path, cost, nodes_expanded) tuple as a_star.
    """
    raise NotImplementedError


def summarize(G, path):
    """Totals for a route.

    Returns a dict:
      - "distance_m": float, sum of edge lengths along path
      - "outdoor_m": float, sum of lengths of the "outdoor" edges
      - "stairs": int, number of staircases; a run of consecutive stair edges
        counts as one
    A path of one node gives all zeros.
    """
    raise NotImplementedError
