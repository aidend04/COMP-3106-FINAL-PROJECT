import heapq
import math

from .graph import distance_m


def straight_line(G, goal):
    raise NotImplementedError


def a_star(G, start, goal, weight, heuristic=None):
    raise NotImplementedError


def dijkstra(G, start, goal, weight):
    raise NotImplementedError


def summarize(G, path):
    raise NotImplementedError
