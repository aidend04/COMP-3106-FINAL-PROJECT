import json
import math
import itertools
import networkx as nx
import pytest

from campus_router import fuzzy
from campus_router.graph import load_graph, without_stairs
from campus_router.search import a_star, dijkstra, straight_line, summarize
from campus_router.weather import wind_chill

def weight(u, v, edge):
    return edge["length"]

def make_weight(weather,prefs):
    def weight(u, v, edge):
        return edge["length"] * fuzzy.penalty(edge, weather, prefs)
    return weight

def campus_buildings(G):
    return [node for node in G.nodes if not node.startswith("J")]

def write_graph(tmp_path, nodes, edges):
    data = {
        "image": "map.png",             
        "metres_per_pixel": 1,  
        "nodes": nodes,
        "edges": edges
    }
    path = tmp_path / "graph.json"
    with open(path,"w",encoding="utf-8") as file:
        json.dump(data,file)
    return path


def test_shortest_route_uses_tunnel(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 2, "y": 1},
        {"id": "C", "name": "C", "x": 2, "y": 4},
        {"id": "D", "name": "D", "x": 5, "y": 2},
    ]

    edges = [
        # Short outdoor route
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "D", "type": "outdoor"},

        # Longer sheltered route
        {"from": "A", "to": "C", "type": "tunnel"},
        {"from": "C", "to": "D", "type": "tunnel"},
    ]
    
    prefs = {"weather_tolerance": 0, "indoor_preference": 5, "stair_avoidance": 0}
    
    mild = {"wind_chill": 20, "precipitation": 0}
    cold = {"wind_chill": -30, "precipitation": 0}
            
    file = write_graph(tmp_path, nodes,edges)    
    G = load_graph(file)
    
    path, _, _ = a_star(G, "A", "D", make_weight(mild,prefs))
    assert path == ["A", "B", "D"]
    
    path, _, _ = a_star(G, "A", "D", make_weight(cold,prefs))
    assert path == ["A", "C", "D"]
    


def test_no_stairs_mode_avoids_stairs(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 2, "y": 1},
        {"id": "C", "name": "C", "x": 2, "y": 4},
        {"id": "D", "name": "D", "x": 5, "y": 2},
    ]

    edges = [
        # Short outdoor route
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "D", "type": "outdoor", "stairs": 1},

        # Longer sheltered route
        {"from": "A", "to": "C", "type": "tunnel"},
        {"from": "C", "to": "D", "type": "tunnel"},
    ]
    
            
    file = write_graph(tmp_path, nodes,edges)    
    G = load_graph(file)
    H = without_stairs(G)
    
    path, _, _ = a_star(G, "A", "D", weight)
    assert path == ["A", "B", "D"]
    assert summarize(G, path)["stairs"] == 1

    path, _, _ = a_star(H, "A", "D", weight)
    assert path == ["A", "C", "D"]
    assert summarize(H, path)["stairs"] == 0

    assert G["B"]["D"]["stairs"] == 1
    assert not H.has_edge("B", "D")

def test_a_star_matches_dijkstra(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 3, "y": 4},
        {"id": "C", "name": "C", "x": 6, "y": 2},
        {"id": "D", "name": "D", "x": 10, "y": 5},
        {"id": "E", "name": "E", "x": 12, "y": 8},
        {"id": "F", "name": "F", "x": 6, "y": 8},
    ]

    edges = [
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "C", "type": "tunnel"},
        {"from": "C", "to": "D", "type": "outdoor"},
        {"from": "D", "to": "E", "type": "outdoor"},

        {"from": "A", "to": "F", "type": "outdoor"},
        {"from": "F", "to": "D", "type": "tunnel"},
        {"from": "B", "to": "F", "type": "outdoor"},
        {"from": "C", "to": "E", "type": "outdoor"},
    ]
    
        
    file = write_graph(tmp_path, nodes,edges)
    G = load_graph(file)
    _, a_cost, _ = a_star(G, "A", "E", weight)
    _, d_cost, _ = dijkstra(G, "A", "E", weight)
    assert math.isclose(a_cost, d_cost)
    
    


def test_heuristic_never_overestimates(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 2, "y": 1},
        {"id": "C", "name": "C", "x": 2, "y": 4},
        {"id": "D", "name": "D", "x": 5, "y": 2},
    ]
    
    edges = [
        # Short outdoor route
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "D", "type": "outdoor"},
    
        # Longer sheltered route
        {"from": "A", "to": "C", "type": "tunnel"},
        {"from": "C", "to": "D", "type": "tunnel"},
    ]
    
    file = write_graph(tmp_path, nodes,edges)
    G = load_graph(file)
    
    weather = {"wind_chill": -30, "precipitation": 0}
    prefs = {"weather_tolerance": 0, "indoor_preference": 5, "stair_avoidance": 0}
    
    h = straight_line(G, "D")
    for node in G.nodes: 
        
        _, true_cost, _ = dijkstra(G, node, "D", make_weight(weather, prefs))
        assert h(node) <= true_cost


def test_no_route(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 3, "y": 4},
        {"id": "C", "name": "C", "x": 6, "y": 2},
        {"id": "D", "name": "D", "x": 10, "y": 5},
        {"id": "E", "name": "E", "x": 12, "y": 8},
    ]

    edges = [
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "C", "type": "tunnel"},
        {"from": "D", "to": "E", "type": "outdoor"},
    ]

    
    file = write_graph(tmp_path, nodes,edges)
    G = load_graph(file)
    assert a_star(G, "A", "E", weight) == (None, math.inf, 3)
    


def test_unknown_node_in_edge(tmp_path):
    nodes = [
        {"id": "A", "name": "A", "x": 0, "y": 0},
        {"id": "B", "name": "B", "x": 3, "y": 4},
        {"id": "C", "name": "C", "x": 6, "y": 2},
    ]

    edges = [
        {"from": "A", "to": "B", "type": "outdoor"},
        {"from": "B", "to": "C", "type": "tunnel"},
        {"from": "C", "to": "D", "type": "outdoor"},  # D doesn't exist
    ]
    
    path = write_graph(tmp_path,nodes,edges)
    
    with pytest.raises(ValueError):
        G = load_graph(path)


def test_penalty_at_least_one():
    weather_cases = [
        {"wind_chill": 15, "precipitation": 0},    # testing mild weather 
        {"wind_chill": -30, "precipitation": 0},   # testing cold weather
        {"wind_chill": 10, "precipitation": 8},    # testing rain
        {"wind_chill": -30, "precipitation": 8},   # cold and heavy rain
        {"wind_chill": -50, "precipitation": 20},  # beyond the ranges, tests clamping
    ]
    pref_cases = [
        {"weather_tolerance": 0, "indoor_preference": 0, "stair_avoidance": 0},
        {"weather_tolerance": 5, "indoor_preference": 5, "stair_avoidance": 5},
        {"weather_tolerance": 10, "indoor_preference": 10, "stair_avoidance": 10},
        {"weather_tolerance": 0, "indoor_preference": 10, "stair_avoidance": 10},
        {"weather_tolerance": 10, "indoor_preference": 0, "stair_avoidance": 0},
    ]

    for edge_type in ["outdoor", "tunnel"]:
        for stairs in [0, 1]:
            edge = {"type": edge_type, "stairs": stairs}
            for weather in weather_cases:
                for prefs in pref_cases:
                    result = fuzzy.penalty(edge, weather, prefs)
                    assert result >= 1


def test_worse_weather_raises_outdoor_penalty():
    edge = {"type": "outdoor", "stairs": 0}
    
    prefs = {"weather_tolerance": 0, "indoor_preference": 5, "stair_avoidance": 0}

    mild = {"wind_chill": 20, "precipitation": 0}
    cold = {"wind_chill": -15, "precipitation": 0}
    rainy = {"wind_chill": 10, "precipitation": 5}

    mild_penalty = fuzzy.penalty(edge, mild, prefs)
    cold_penalty = fuzzy.penalty(edge, cold, prefs)
    rainy_penalty = fuzzy.penalty(edge, rainy, prefs)

    assert cold_penalty > mild_penalty
    assert rainy_penalty > mild_penalty


def test_wind_chill():
    assert wind_chill(-10, 20) == pytest.approx(-17.86, abs=0.01)
    assert wind_chill(15, 30) == 15
    assert wind_chill(-20, 3) == -20
    assert wind_chill(10, 20) < 10
    assert wind_chill(-10, 4.8) < -10


def test_campus_graph_connected():
    G = load_graph()
    assert nx.is_connected(G)

def test_campus_all_buildings_reachable_without_stairs():
    G = load_graph()
    H = without_stairs(G)
    
    buildings = campus_buildings(G)
    

    start = buildings[0]
    
    for other in buildings[1:]:
        assert nx.has_path(H, start, other)

def test_campus_no_stairs_routes_have_zero_stairs():
    G = load_graph()
    H = without_stairs(G)
    
    buildings = campus_buildings(G)
    for start, goal in itertools.combinations(buildings, 2):
        path, _, _ = a_star(H, start, goal, weight)
        assert path is not None
        assert summarize(H, path)["stairs"] == 0


