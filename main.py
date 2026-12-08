import argparse
import sys
from datetime import date

from campus_router import fuzzy, weather
from campus_router.experts import EXPERTS
from campus_router.graph import load_graph, without_stairs
from campus_router.route_map import draw_route
from campus_router.search import a_star, dijkstra, summarize


def find_edge_type(edge):
    """The kind of step an edge belongs to, for merging edges into directions.

    Returns "stairs" or "outdoor stairs" for an edge with stairs, "outdoor" for an
    outdoor path, the tunnel's letter (e.g. "A") for a lettered tunnel, or "unnamed"
    for a tunnel link with no letter (e.g. Tory <-> University Centre).
    """
    if edge["stairs"] > 0:
        return "outdoor stairs" if edge["type"] == "outdoor" else "stairs"
    elif edge["type"] == "outdoor":
        return "outdoor"
    else:
        return edge["tunnel"] or "unnamed"


def sentence(G, edge_type, start, end, length, next_type=None):
    """One written step: what to do, from where, to where, and how far.

    edge_type is the step's kind (from find_edge_type), start and end are node ids,
    length is in metres, and next_type is the kind of the step after this one (None
    if the step ends at a building or the end of the route).

    Returns a string such as "take tunnel D from Steacie Building to Health Sciences
    Building (72 m)".
    """
    # What to do.
    if edge_type in ("stairs", "outdoor stairs"):
        text = "take the stairs"
    elif edge_type == "outdoor":
        text = "walk outside"
    elif edge_type == "unnamed":
        text = "take the tunnel"
    else:
        text = f"take tunnel {edge_type}"

    in_tunnel = edge_type not in ("outdoor", "stairs", "outdoor stairs")

    # Where the step ends: a building by name, or else what comes next.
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

        # The kind changed: close the old step, then start a new one at u.
        if step_type is not None and edge_type != step_type:
            steps.append(sentence(G, step_type, step_start, u, step_length, edge_type))
            step_start = u
            step_length = 0
        step_type = edge_type
        step_length += G[u][v]["length"]

        # Arriving at a building closes the step.
        if not v.startswith("J"):
            steps.append(sentence(G, step_type, step_start, v, step_length))
            step_start = v
            step_type = None
            step_length = 0

    # The route ended at a junction rather than a building: close the last step.
    if step_type is not None:
        steps.append(sentence(G, step_type, step_start, path[-1], step_length))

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

    # Options
    parser.add_argument("--hour", type=int, default=None, choices=range(0, 24),
                        help="hour of past weather to use, 0-23 (with --date)")
    parser.add_argument("--date", type=date.fromisoformat, default=None,
                        help="date of past weather to use, YYYY-MM-DD (with --hour)")
    parser.add_argument("--accessible", action="store_true",
                        help="remove every edge with stairs")
    parser.add_argument("--stair-avoidance", type=int, default=0, choices=range(0, 11),
                        help="0-10, higher avoids stairs more (default 0)")
    parser.add_argument("--weather-tolerance", type=int, default=5, choices=range(0, 11),
                        help="0-10, lower is more bothered by cold and rain (default 5)")
    parser.add_argument("--indoor-preference", type=int, default=5, choices=range(0, 11),
                        help="0-10, higher prefers tunnels (default 5)")
    parser.add_argument("--file", default=None,
                        help="save the route image to this file instead of showing it")
    parser.add_argument("--compare", action="store_true",
                        help="also run Dijkstra and print both costs and nodes expanded")
    parser.add_argument("--expert", choices=EXPERTS, default="baseline",
                        help="whose fuzzy rules to use (default: baseline, our rules)")
    args = parser.parse_args(argv)

    # Check the building codes before fetching the weather, so a typo fails straight away.
    # Codes are case-insensitive. Junction ids (J...) are in the graph but aren't buildings.
    graph = load_graph()
    buildings = sorted(node for node in graph if not node.startswith("J"))
    args.start = args.start.upper()
    args.goal = args.goal.upper()
    for code in (args.start, args.goal):
        if code not in buildings:
            print(f"Unknown building code: {code}. Choose from: {', '.join(buildings)}")
            return 1

    # Weather: past weather if --date and --hour are given, otherwise current weather.
    if (args.date is None) != (args.hour is None):  # exactly one given
        parser.error("--date and --hour must be used together")
    elif args.date is None:  # neither given
        w = weather.current_weather()
    else:  # both given
        w = weather.historical_weather(args.date.isoformat(), args.hour)

    # Show the weather being used, so it's clear why the route goes inside or out.
    when = "now" if args.date is None else f"{args.date.isoformat()} {args.hour:02d}:00"
    print(
        f"Weather ({when}): {w['temperature']:.1f} C, feels like {w['wind_chill']:.1f} C, "
        f"wind {w['wind_speed']:.0f} km/h, {w['precipitation']:.1f} mm/h"
    )

    if args.accessible:
        graph = without_stairs(graph)

    prefs = {
        "weather_tolerance": args.weather_tolerance,
        "indoor_preference": args.indoor_preference,
        "stair_avoidance": args.stair_avoidance,
    }
    rules = EXPERTS[args.expert]

    # Edge cost for A*: length times the chosen expert's fuzzy penalty.
    def weight(u, v, edge):
        return edge["length"] * fuzzy.penalty(edge, w, prefs, rules=rules)

    if args.start in graph and args.goal in graph:
        path, cost, nodes = a_star(graph, args.start, args.goal, weight)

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
            f"Total ({args.expert} rules): {totals['distance_m']:.0f} m "
            f"({totals['outdoor_m']:.0f} m outdoors), "
            f"{totals['stairs']} staircase(s)"
        )

        draw_route(graph, path, args.file)

        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
