import argparse
import sys
from datetime import date

from campus_router import fuzzy, weather
from campus_router.graph import load_graph, without_stairs
from campus_router.route_map import draw_route
from campus_router.search import a_star, dijkstra, summarize


def find_edge_type(edge): 
    if edge["stairs"]>0:
        return "outdoor stairs" if edge["type"] == "outdoor" else "stairs"
    elif edge["type"] == "outdoor":
        return "outdoor"
    else:
        return edge['tunnel'] or "unnamed"

#makes the sentence given some keywords and length of point     
def sentence(G, edge_type,start,end,length,next_type=None):
    if edge_type in ("stairs", "outdoor stairs"):
        text = "take the stairs"
        
    elif edge_type == "outdoor":
        text = "walk outside"
    elif edge_type == "unnamed":
        
        text = "take the tunnel"
    else:
        text = f"take tunnel {edge_type}"
    
    in_tunnel = edge_type not in ("outdoor", "stairs", "outdoor stairs")

        
    if not end.startswith("J"):
        goal = f"to {G.nodes[end]['name']}"
    elif next_type in ("stairs", "outdoor stairs"):
        goal = "until you reach the stairs"
    elif next_type == "outdoor" and in_tunnel:
        goal = "until you exit the tunnel"
    elif edge_type in ("stairs", "outdoor stairs"):
        goal = "to the end of the stairs"
    elif next_type == "unnamed":
        goal = "until you reach the next tunnel"
    elif next_type == "outdoor":
        goal = "until you reach the outdoor path"
    elif next_type is not None:
        goal = f"until you reach tunnel {next_type}"
    else:
        goal = "to the end of the route"
    return f"{text} from {G.nodes[start]['name']} {goal} ({length:.0f} m)"
    
    
    



def directions(G, path):
    """Written step-by-step directions for path (a list of node ids).

    Returns a list of strings, one per step. Consecutive edges of the same kind
    (same tunnel, or outdoors) merge into one step, and a new step starts at
    each building and each run of stairs.
    """
    steps = []
    step_start = path[0]
    step_type = None
    step_length = 0
    
    for u, v in zip(path, path[1:]):
        
        edge_type = find_edge_type(G[u][v])
        
        # the type changed so close the old step then add this edge's length.
        if step_type is not None and edge_type != step_type:
            steps.append(sentence(G,step_type,step_start,u,step_length,edge_type)) 
            step_start = u
            step_length = 0
        step_type = edge_type
        step_length += G[u][v]["length"]
        
        # arriving at a building closes the step.
        if not v.startswith("J"):
            steps.append(sentence(G,step_type,step_start,v,step_length))
            step_start = v
            step_type = None
            step_length = 0
            
    
    if step_type is not None:
        steps.append(sentence(G,step_type,step_start,path[-1],step_length))
    
    return steps 
            
            



def main(argv=None):
    """Command line: parse arguments, plan the route, print it and draw it.

    argv: list of argument strings (None means sys.argv[1:]).

    Returns an int exit code: 0 on success, 1 if no allowed route exists or a
    building code is unknown.
    """
    parser = argparse.ArgumentParser("plan a route")
    parser.add_argument("start", help="starting building code")
    parser.add_argument("goal", help="destination building code")
    
    

    #options
    parser.add_argument("--hour", type=int, default=None, help="0-23",choices=range(0, 24))
    parser.add_argument("--date", type=date.fromisoformat,default=None, help="Date in YYYY-MM-DD format")
    parser.add_argument("--accessible", action="store_true")               
    parser.add_argument("--stair-avoidance", type=int, default=0,choices=range(0, 11))
    parser.add_argument("--weather-tolerance", type=int, default=5,choices=range(0, 11))
    parser.add_argument("--indoor-preference", type=int,default=5,choices=range(0, 11))
    parser.add_argument("--file", default=None)
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args(argv)
    
    
    
    
    #using historical weather or weather or current one 
    if (args.date is None) != (args.hour is None):   # exactly one given
        parser.error("--date and --hour must be used together")
    elif args.date is None:                           # neither given
        w = weather.current_weather()
    else:                                             # both given
        w = weather.historical_weather(args.date.isoformat(), args.hour)
    
    graph = load_graph()
    

    if args.accessible: 
        graph = without_stairs(graph)


    prefs = {
        "weather_tolerance": args.weather_tolerance,
        "indoor_preference": args.indoor_preference, 
        "stair_avoidance": args.stair_avoidance
    }
    
    #defining weight function 
    def weight(u,v,edge):
        return edge["length"]* fuzzy.penalty(edge,w,prefs)
    
    
    
    if args.start in graph and args.goal in graph:
        path, cost, nodes =a_star(graph, args.start, args.goal, weight)
        
       
        if path is None:
            print("No path exists")
            return 1 
        
        for number, step in enumerate(directions(graph, path), 1):
            print(f"{number}. {step}")
        
        
        
        if args.compare: 
            d_path, d_cost, d_nodes = dijkstra(graph, args.start, args.goal, weight)
            print(f"A*:       cost {cost:.1f}, {nodes} nodes expanded")
            print(f"Dijkstra: cost {d_cost:.1f}, {d_nodes} nodes expanded")
        
        totals = summarize(graph, path)
        print(
            f"Total: {totals['distance_m']:.0f} m "
            f"({totals['outdoor_m']:.0f} m outdoors), "
            f"{totals['stairs']} staircase(s)"
        )
            
        draw_route(graph,path,args.file)

        return 0
    
    return 1
        
        



if __name__ == "__main__":
    sys.exit(main())
