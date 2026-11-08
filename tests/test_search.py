import json
import math

import networkx as nx
import pytest

from campus_router import fuzzy
from campus_router.graph import load_graph, without_stairs
from campus_router.search import a_star, dijkstra, straight_line, summarize
from campus_router.weather import wind_chill


def write_graph(tmp_path, nodes, edges):
    raise NotImplementedError


def test_shortest_route_uses_tunnel(tmp_path):
    raise NotImplementedError


def test_no_stairs_mode_avoids_stairs(tmp_path):
    raise NotImplementedError


def test_a_star_matches_dijkstra(tmp_path):
    raise NotImplementedError


def test_heuristic_never_overestimates(tmp_path):
    raise NotImplementedError


def test_no_route(tmp_path):
    raise NotImplementedError


def test_unknown_node_in_edge(tmp_path):
    raise NotImplementedError


def test_penalty_at_least_one():
    raise NotImplementedError


def test_worse_weather_raises_outdoor_penalty():
    raise NotImplementedError


def test_wind_chill():
    raise NotImplementedError


def test_campus_graph_connected():
    raise NotImplementedError


def test_campus_all_buildings_reachable_without_stairs():
    raise NotImplementedError


def test_campus_no_stairs_routes_have_zero_stairs():
    raise NotImplementedError
