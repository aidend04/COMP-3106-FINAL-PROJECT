"""Run the proposal's route experiments and save the results and figures for the report.

python run_experiments.py                  made-up weather, no internet needed
python run_experiments.py --real-weather   real hours from the Open-Meteo archive (needs internet)
"""

import argparse
import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt

from campus_router import fuzzy
from campus_router.experts import EXPERTS
from campus_router.graph import load_graph, without_stairs
from campus_router.route_map import draw_route
from campus_router.search import a_star, dijkstra, summarize
from campus_router.weather import historical_weather, wind_chill
from main import directions


plt.switch_backend("Agg")  # Save figures without opening windows.

OUTPUT_FOLDER = Path(__file__).resolve().parent / "output" / "experiments"
ROUTE_PAIRS = [("ML", "NI"), ("NI", "RB"), ("TB", "ML"), ("PA", "RB"), ("ME", "NN")]

# Made-up conditions: name, temperature (C), wind (km/h), rain (mm/h).
WEATHER_CASES = [("Mild", 20, 0, 0), ("Cold", -15, 20, 0), ("Rainy", 10, 10, 5)]

# Real Carleton hours from the Open-Meteo archive: name, date, hour (same order as above).
REAL_WEATHER_CASES = [
    ("Mild", "2025-09-02", 10),  # 21.9 C, dry, wind 4 km/h
    ("Cold", "2025-02-01", 9),   # -19.1 C (feels like -26.9), dry; same as the demo
    ("Rainy", "2025-09-22", 9),  # 17.2 C, 6.8 mm/h
]

# Change one setting at a time from Default.
# Columns: name, weather tolerance, indoor preference, stair avoidance, remove stairs.
SETTINGS = [
    ("Default", 5, 5, 0, False),
    ("Prefer outdoors", 5, 0, 0, False),
    ("Prefer indoors", 5, 10, 0, False),
    ("Avoid stairs", 5, 5, 10, False),
    ("No stairs", 5, 5, 0, True),
    ("Low tolerance", 0, 5, 0, False),
    ("High tolerance", 10, 5, 0, False),
]


def distance_only_weight(current_node, next_node, edge_attributes):
    """Use edge length as cost. A* supplies all three arguments."""
    return edge_attributes["length"]


def route_totals(graph, path):
    """Keep missing routes separate from routes with zero distance."""
    if path is None:
        return {"distance_m": None, "outdoor_m": None, "stairs": None}
    return summarize(graph, path)


def run_case(graph, start_node, goal_node, weather_conditions, preferences, rules=fuzzy.RULES):
    """Compare three searches with the same map and fixed settings.

    rules picks the expert; the default is our own rule list (the baseline expert).
    """
    # Like main.py, calculate each cost when the search asks for it.
    def weather_weight(current_node, next_node, edge_attributes):
        """Use the weather, preferences and rules for this case."""
        multiplier = fuzzy.penalty(edge_attributes, weather_conditions, preferences, rules=rules)
        return edge_attributes["length"] * multiplier

    distance_path, distance_cost, distance_nodes = a_star(
        graph, start_node, goal_node, distance_only_weight
    )
    path, cost, nodes = a_star(graph, start_node, goal_node, weather_weight)
    dijkstra_path, dijkstra_cost, dijkstra_nodes = dijkstra(
        graph, start_node, goal_node, weather_weight
    )
    totals = route_totals(graph, path)
    distance_totals = route_totals(graph, distance_path)
    costs_match = (
        (path is None) == (dijkstra_path is None)
        and math.isclose(cost, dijkstra_cost)
    )
    extra_distance = None
    if path is not None and distance_path is not None:
        extra_distance = totals["distance_m"] - distance_totals["distance_m"]
    result = {
        "route_found": path is not None,
        "distance_m": totals["distance_m"],
        "outdoor_m": totals["outdoor_m"],
        "stairs": totals["stairs"],
        "distance_only_m": distance_totals["distance_m"],
        "distance_only_outdoor_m": distance_totals["outdoor_m"],
        "distance_only_stairs": distance_totals["stairs"],
        "extra_distance_vs_shortest_m": extra_distance,
        "route_changed": path != distance_path,
        "a_star_cost": cost,
        "dijkstra_cost": dijkstra_cost,
        "a_star_nodes": nodes,
        "dijkstra_nodes": dijkstra_nodes,
        "costs_match": costs_match,
        "path": " -> ".join(path) if path is not None else "",
    }
    return result, distance_path, path


def run_experts(graph, weather_cases):
    """Run every trip in every weather once per expert, with the Default preferences.

    5 trips x 3 weathers x 3 experts = 45 results. Only the rule list changes between experts.
    """
    results = []
    for start_node, goal_node in ROUTE_PAIRS:
        for weather_name, temperature, wind_speed, rain in weather_cases:
            weather_conditions = {
                "temperature": temperature, "wind_speed": wind_speed,
                "wind_chill": wind_chill(temperature, wind_speed), "precipitation": rain,
            }
            for expert_name, rules in EXPERTS.items():
                result, _, _ = run_case(graph, start_node, goal_node, weather_conditions,
                                        fuzzy.DEFAULT_PREFS, rules)
                result.update({
                    "start": start_node,
                    "goal": goal_node,
                    "weather": weather_name,
                    "expert": expert_name,
                })
                results.append(result)
    return results


def save_results_table(results, folder, weather_source):
    """Show both routes side by side, with all distances in metres."""
    rows = []
    changed_rows = []
    for result in results:
        if result["setting"] != "Default":
            continue
        row = [f"{result['start']} to {result['goal']}", result["weather"]]
        for column in ["distance_only_m", "distance_only_outdoor_m", "distance_only_stairs",
                       "distance_m", "outdoor_m", "stairs", "extra_distance_vs_shortest_m"]:
            value = result[column]
            if value is None:
                row.append("No route")
            elif column in ["stairs", "distance_only_stairs"]:
                row.append(str(value))
            else:
                row.append(f"{value:.1f}")
        rows.append(row)
        changed_rows.append(result["route_changed"])

    figure, axis = plt.subplots(figsize=(8.5, 8))
    axis.axis("off")
    headers = ["Trip", "Weather", "Total\n(m)", "Outside\n(m)", "Staircase\ncount",
               "Total\n(m)", "Outside\n(m)", "Staircase\ncount", "Added\nwalk (m)"]
    widths = [0.115, 0.11, 0.105, 0.105, 0.12, 0.105, 0.105, 0.12, 0.115]
    table = axis.table(cellText=rows, colLabels=headers, colWidths=widths,
                       cellLoc="center", bbox=(0, 0.18, 1, 0.70))
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    for (row_number, column_number), cell in table.get_celld().items():
        cell.set_edgecolor("#D3DCE5")
        cell.set_linewidth(0.5)
        if row_number == 0:
            cell.set_height(cell.get_height() * 1.5)
            cell.set_facecolor("#17324D")
            cell.set_text_props(color="white", weight="bold")
        else:
            group_number = (row_number - 1) // 3
            cell.set_facecolor("#EFF3F7" if group_number % 2 == 0 else "white")
            if changed_rows[row_number - 1] and column_number >= 5:
                cell.set_text_props(color="#006A73", weight="bold")
    axis.text(0.39, 0.91, "Distance only", ha="center", weight="bold", fontsize=11)
    axis.text(0.72, 0.91, "Weather aware", ha="center", weight="bold", fontsize=11)
    figure.suptitle("Weather experiments: route comparison", fontsize=16, weight="bold")
    figure.text(0.5, 0.93,
                f"Five trips in three weather conditions ({weather_source}). Stairs allowed.",
                ha="center", fontsize=10)
    figure.text(
        0.5, 0.10,
        "Added walk = weather-aware total minus distance-only total (before rounding).\n"
        "Default preferences: weather tolerance 5, indoor preference 5, stair avoidance 0.",
        ha="center", fontsize=9, linespacing=1.5
    )
    figure.subplots_adjust(left=0.02, right=0.98, top=0.90, bottom=0.04)
    figure.savefig(folder / "results_table.png", dpi=250)
    figure.savefig(folder / "results_table.pdf")
    plt.close(figure)


# The one-preference-at-a-time comparison: which value each setting changes.
PREFERENCE_COLUMNS = [
    ("Default", "outdoor_m"),
    ("Prefer outdoors", "outdoor_m"),
    ("Prefer indoors", "outdoor_m"),
    ("Low tolerance", "outdoor_m"),
    ("High tolerance", "outdoor_m"),
    ("Default", "stairs"),
    ("Avoid stairs", "stairs"),
    ("No stairs", "stairs"),
]


def save_preference_table(results, folder):
    """Save the cold-weather results for each setting, one row per trip, as a CSV."""
    # Group the cold results by trip, then by setting: by_trip["ML to NI"]["Default"].
    by_trip = {}
    for result in results:
        if result["weather"] == "Cold":
            trip = f"{result['start']} to {result['goal']}"
            by_trip.setdefault(trip, {})[result["setting"]] = result

    rows = []
    for trip, settings in by_trip.items():
        row = [trip]
        for setting, key in PREFERENCE_COLUMNS:
            value = settings[setting][key]
            if value is None:
                row.append("No route")
            elif key == "outdoor_m":
                row.append(f"{value:.1f}")
            else:
                row.append(value)
        rows.append(row)

    header = ["Trip"] + [
        f"{setting} {'outdoor m' if key == 'outdoor_m' else 'stairs'}"
        for setting, key in PREFERENCE_COLUMNS
    ]
    with (folder / "preference_table.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def save_expert_table(expert_results, folder):
    """Save one row per weather and expert, totalled over the 5 trips, as a CSV.

    Returns how many of the 15 (trip, weather) cases all three experts chose the same route.
    """
    # Both weather modes use the names Mild, Cold and Rainy, in that order.
    weather_names = [name for name, _, _, _ in WEATHER_CASES]
    rows = []
    for weather_name in weather_names:
        for expert_name in EXPERTS:
            total_outdoor_m = 0
            total_extra_distance = 0
            route_changed_count = 0
            for result in expert_results:
                if result["weather"] == weather_name and result["expert"] == expert_name:
                    if result["outdoor_m"] is not None:
                        total_outdoor_m += result["outdoor_m"]
                    if result["extra_distance_vs_shortest_m"] is not None:
                        total_extra_distance += result["extra_distance_vs_shortest_m"]
                    if result["route_changed"]:
                        route_changed_count += 1
            rows.append([
                weather_name,
                expert_name,
                f"{total_outdoor_m:.1f}",
                f"{total_extra_distance:.1f}",
                route_changed_count,
            ])

    header = ["Weather", "Expert", "Total outdoor m", "Total added distance m", "Trips changed"]
    with (folder / "experts_table.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)

    # The experts agree on a case when all three paths are the same (a set of them has size 1).
    agree_count = 0
    for weather_name in weather_names:
        for start_node, goal_node in ROUTE_PAIRS:
            paths = []
            for result in expert_results:
                if (result["weather"] == weather_name and result["start"] == start_node
                        and result["goal"] == goal_node):
                    paths.append(result["path"])
            if len(set(paths)) == 1:
                agree_count += 1
    return agree_count


def save_route_example(graph, mild_path, cold_path, weather_cases, folder, weather_source):
    """Use the team's map drawing, then put the two saved maps side by side."""
    # Labels come from the weather actually used: weather_cases[0] is Mild, [1] is Cold.
    mild_name, mild_temperature, _, mild_rain = weather_cases[0]
    cold_name, cold_temperature, _, cold_rain = weather_cases[1]
    example_paths = [
        (f"{mild_name}: {mild_temperature:.0f} C, {mild_rain:.1f} mm/h", mild_path,
         folder / "route_mild.png"),
        (f"{cold_name}: {cold_temperature:.0f} C, {cold_rain:.1f} mm/h", cold_path,
         folder / "route_cold.png"),
    ]
    horizontal_positions = []
    vertical_positions = []
    for node in mild_path + cold_path:
        horizontal_positions.append(graph.nodes[node]["x"])
        vertical_positions.append(graph.nodes[node]["y"])

    written_directions = [
        f"ME to NN: Mild and Cold weather ({weather_source}); default preferences."
    ]
    for label, path, image_file in example_paths:
        # Set the same map area for both pictures. draw_route saves and closes each one.
        plt.figure(figsize=(5, 5), dpi=200)
        plt.xlim(min(horizontal_positions) - 55, max(horizontal_positions) + 55)
        plt.ylim(max(vertical_positions) + 40, min(vertical_positions) - 40)
        draw_route(graph, path, image_file)
        written_directions.append("\n" + label)
        for number, step in enumerate(directions(graph, path), 1):
            written_directions.append(f"{number}. {step}")

    # The routes are already drawn. This part only arranges their saved pictures.
    figure, axes = plt.subplots(1, 2, figsize=(8, 6.5))
    for axis, (label, path, image_file) in zip(axes, example_paths):
        axis.imshow(plt.imread(image_file))
        totals = summarize(graph, path)
        axis.set_title(
            f"{label}\n{totals['distance_m']:.0f} m total | "
            f"{totals['outdoor_m']:.0f} m outdoors\nStaircases: {totals['stairs']}",
            fontsize=11, pad=12
        )
        axis.axis("off")
    figure.suptitle("Mackenzie to Nideyinan: a weather switch", fontsize=16, weight="bold")
    figure.text(
        0.5, 0.02,
        "Same trip and default preferences. Stairs allowed. Only the weather changes.\n"
        f"Weather: {weather_source}. Map: Carleton University.",
        ha="center", fontsize=9
    )
    figure.tight_layout(rect=(0, 0.08, 1, 0.93))
    figure.savefig(folder / "route_example.png", dpi=250)
    figure.savefig(folder / "route_example.pdf")
    plt.close(figure)
    directions_text = "\n".join(written_directions) + "\n"
    (folder / "directions.txt").write_text(directions_text, encoding="utf-8")


# One edge of each kind the fuzzy rules tell apart (outdoor/tunnel, with/without stairs).
TEST_EDGES = [
    {"type": edge_type, "stairs": stairs}
    for edge_type in ("outdoor", "tunnel")
    for stairs in (0, 1)
]


def save_checks(graph, results, weather_cases, folder, weather_source,
                expert_results, experts_agree):
    """Record the proposal's basic checks without adding a test framework."""
    matching_costs = 0
    stair_free_routes = 0
    accessible_cases = 0
    for result in results:
        if result["costs_match"]:
            matching_costs += 1
        if result["setting"] == "No stairs":
            accessible_cases += 1
            if result["route_found"] and result["stairs"] == 0:
                stair_free_routes += 1

    # Penalty >= 1 over a grid of the whole input range, not just the weather that was run.
    smallest_penalty = math.inf
    preference_levels = (0, 5, 10)
    for chill in range(-30, 21, 5):
        for rain in (0, 2, 5, 8):
            weather_conditions = {"wind_chill": chill, "precipitation": rain}
            for tolerance in preference_levels:
                for indoor_preference in preference_levels:
                    for stair_avoidance in preference_levels:
                        preferences = {
                            "weather_tolerance": tolerance,
                            "indoor_preference": indoor_preference,
                            "stair_avoidance": stair_avoidance,
                        }
                        for edge in TEST_EDGES:
                            multiplier = fuzzy.penalty(edge, weather_conditions, preferences)
                            smallest_penalty = min(smallest_penalty, multiplier)

    # Outdoor penalty in each weather that was run, for someone who prefers shelter.
    # weather_cases is in the order Mild, Cold, Rainy.
    outdoor_penalties = []
    shelter_preferences = {"weather_tolerance": 0, "indoor_preference": 10, "stair_avoidance": 0}
    outdoor_edge = {"type": "outdoor", "stairs": 0}
    for _, temperature, wind_speed, rain in weather_cases:
        weather_conditions = {
            "wind_chill": wind_chill(temperature, wind_speed), "precipitation": rain,
        }
        outdoor_penalties.append(
            fuzzy.penalty(outdoor_edge, weather_conditions, shelter_preferences)
        )

    # Block a destination on a copy. Leave the real campus graph intact.
    blocked_graph = without_stairs(graph)
    blocked_graph.remove_edges_from(list(blocked_graph.edges("NI")))
    no_route_reported = True
    for search in [a_star, dijkstra]:
        path, cost, nodes = search(blocked_graph, "ML", "NI", distance_only_weight)
        if path is not None or cost != math.inf:
            no_route_reported = False
    worse_weather_raises_penalty = (
        outdoor_penalties[1] > outdoor_penalties[0]
        and outdoor_penalties[2] > outdoor_penalties[0]
    )
    # A more tolerant expert should never send you less outside than a more sensitive one.
    # Group outdoor metres by case: outdoor_by_case[("ML", "NI", "Cold")]["baseline"].
    outdoor_by_case = {}
    for result in expert_results:
        case = (result["start"], result["goal"], result["weather"])
        outdoor_by_case.setdefault(case, {})[result["expert"]] = result["outdoor_m"]
    experts_in_order = 0
    for outdoor in outdoor_by_case.values():
        if None in outdoor.values():
            continue
        if outdoor["tolerant"] >= outdoor["baseline"] >= outdoor["sensitive"]:
            experts_in_order += 1
    checks = [
        f"Weather inputs: {weather_source}. Route results come from the team's code.",
        f"A* and Dijkstra costs agree: {matching_costs}/{len(results)} settings.",
        f"No-stairs routes found with zero stairs: {stair_free_routes}/{accessible_cases}.",
        f"Penalties stay at least 1: {smallest_penalty >= 1} (minimum {smallest_penalty:.4f}).",
        "Penalty check grid: wind chill -30 to 20 C (steps of 5), rain 0/2/5/8 mm/h, each "
        "preference 0/5/10, outdoor/tunnel edges with/without stairs.",
        f"Worse weather raises the outdoor penalty: {worse_weather_raises_penalty}.",
        "For this check, weather tolerance is 0 and indoor preference is 10.",
        f"Outdoor penalties (mild, cold, rainy): {outdoor_penalties[0]:.3f}, "
        f"{outdoor_penalties[1]:.3f}, {outdoor_penalties[2]:.3f}.",
        f"Both searches report no route in the made-up closure: {no_route_reported}.",
        "Closure check removes all Nicol connections on a copy of the no-stairs graph.",
        f"Experts choose the same route: {experts_agree}/15 cases.",
        "Outdoor metres in the expected order (tolerant >= baseline >= sensitive): "
        f"{experts_in_order}/15 cases.",
        "Manual check: compare each route_<start>_<goal>_cold.png with data/campus_map.png, "
        "data/tunnel_map.png and directions_cold.txt.",
        "Stair preference is a penalty. It does not guarantee fewer staircases on every trip.",
        "Weighted costs are scores. Distances are metres. Nodes processed are not running times.",
    ]
    (folder / "checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print("\n" + "=" * 78 + "\nCHECKS\n" + "=" * 78)
    print("\n".join(checks))


def main():
    """Run 15 cases, change one setting at a time, then save the report files."""
    parser = argparse.ArgumentParser(description="Run the route experiments for the report.")
    parser.add_argument("--real-weather", action="store_true",
                        help="use real Open-Meteo archive weather (needs internet)")
    args = parser.parse_args()

    # Made-up weather by default; real archive weather with --real-weather, saved to its own
    # folder so the two sets of results don't overwrite each other.
    if not args.real_weather:
        weather_cases = WEATHER_CASES
        folder = OUTPUT_FOLDER
        weather_source = "made up"
    else:
        # Same (name, temperature, wind, rain) form as WEATHER_CASES, keeping the names
        # Mild/Cold/Rainy, which the rest of the script looks for.
        weather_cases = []
        for name, date, hour in REAL_WEATHER_CASES:
            w = historical_weather(date, hour)
            weather_cases.append(
                (name, w["temperature"], w["wind_speed"], w["precipitation"])
            )
        folder = OUTPUT_FOLDER / "real_weather"
        weather_source = "Open-Meteo archive"

    graph = load_graph()
    accessible_graph = without_stairs(graph)
    folder.mkdir(parents=True, exist_ok=True)
    results = []
    mild_example_path = None
    # Directions for every trip's Default route in cold weather, for the manual map check.
    cold_directions = [f"Default routes in Cold weather ({weather_source})."]
    print(f"Weather is {weather_source}. Every search uses fixed weather and preferences.")
    print("A* and Dijkstra use weather costs. Distance-only uses edge lengths.")

    case_number = 0
    for start_node, goal_node in ROUTE_PAIRS:
        for weather_name, temperature, wind_speed, rain in weather_cases:
            case_number += 1
            weather_conditions = {
                "temperature": temperature, "wind_speed": wind_speed,
                "wind_chill": wind_chill(temperature, wind_speed), "precipitation": rain,
            }
            print("\n" + "=" * 78)
            print(f"CASE {case_number:02d}/15 | {start_node} -> {goal_node} | {weather_name}")
            print(f"{graph.nodes[start_node]['name']} to {graph.nodes[goal_node]['name']}")
            print(f"{temperature} C | wind {wind_speed} km/h | rain {rain} mm/h "
                  f"({weather_source})")
            print("-" * 78)
            print(f"{'Setting':<18} {'Total m':>9} {'Outdoor m':>10} {'Stairs':>7} "
                  f"{'A* nodes':>9} {'Dijkstra nodes':>15}")
            default_distance = None
            for setting in SETTINGS:
                setting_name, tolerance, indoor_preference, stair_avoidance, remove_stairs = setting
                preferences = {
                    "weather_tolerance": tolerance, "indoor_preference": indoor_preference,
                    "stair_avoidance": stair_avoidance,
                }
                search_graph = accessible_graph if remove_stairs else graph
                search_result, distance_path, path = run_case(
                    search_graph, start_node, goal_node, weather_conditions, preferences
                )
                result = {
                    "case": case_number, "start": start_node, "goal": goal_node,
                    "weather": weather_name, "weather_source": weather_source,
                    "setting": setting_name, "stairs_allowed": not remove_stairs,
                }
                result.update(weather_conditions)
                result.update(preferences)
                result.update(search_result)
                if setting_name == "Default":
                    default_distance = result["distance_m"]
                result["distance_change_from_default_m"] = None
                if path is not None and default_distance is not None:
                    result["distance_change_from_default_m"] = (
                        result["distance_m"] - default_distance
                    )
                results.append(result)
                if setting_name == "Default" and distance_path is not None:
                    print(f"{'Distance only':<18} {result['distance_only_m']:>9.1f} "
                          f"{result['distance_only_outdoor_m']:>10.1f} "
                          f"{result['distance_only_stairs']:>7}")
                if path is None:
                    print(f"{setting_name:<18} No allowed route exists.")
                else:
                    print(f"{setting_name:<18} {result['distance_m']:>9.1f} "
                          f"{result['outdoor_m']:>10.1f} {result['stairs']:>7} "
                          f"{result['a_star_nodes']:>9} {result['dijkstra_nodes']:>15}")
                # Save a map and the directions of each Default cold route for the manual check.
                if setting_name == "Default" and weather_name == "Cold" and path is not None:
                    plt.figure(figsize=(6, 6), dpi=150)
                    draw_route(graph, path, folder / f"route_{start_node}_{goal_node}_cold.png")
                    cold_directions.append(f"\n{start_node} to {goal_node}")
                    for number, step in enumerate(directions(graph, path), 1):
                        cold_directions.append(f"{number}. {step}")
                if start_node == "ME" and goal_node == "NN" and setting_name == "Default":
                    if weather_name == "Mild":
                        mild_example_path = path
                    elif weather_name == "Cold" and mild_example_path is not None:
                        if path is not None:
                            save_route_example(graph, mild_example_path, path,
                                               weather_cases, folder, weather_source)

    directions_text = "\n".join(cold_directions) + "\n"
    (folder / "directions_cold.txt").write_text(directions_text, encoding="utf-8")
    with (folder / "results.csv").open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    save_results_table(results, folder, weather_source)
    save_preference_table(results, folder)
    # Compare the three experts on the same trips and weather, with the Default preferences.
    expert_results = run_experts(graph, weather_cases)
    experts_agree = save_expert_table(expert_results, folder)
    with (folder / "experts_results.csv").open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=expert_results[0].keys())
        writer.writeheader()
        writer.writerows(expert_results)
    save_checks(graph, results, weather_cases, folder, weather_source,
                expert_results, experts_agree)
    print(f"\nSaved results and figures in {folder}")


if __name__ == "__main__":
    main()
