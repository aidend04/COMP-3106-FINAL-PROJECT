"""Run the proposal's route experiments with made-up weather. No internet needed."""

import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt

from campus_router import fuzzy
from campus_router.graph import load_graph, without_stairs
from campus_router.route_map import draw_route
from campus_router.search import a_star, dijkstra, summarize
from campus_router.weather import wind_chill
from main import directions


plt.switch_backend("Agg")  # Save figures without opening windows.

OUTPUT_FOLDER = Path(__file__).resolve().parent / "output" / "experiments"
ROUTE_PAIRS = [("ML", "NI"), ("NN", "HS"), ("TB", "ML"), ("PA", "RB"), ("ME", "NN")]

# Made-up conditions: name, temperature (C), wind (km/h), rain (mm/h).
WEATHER_CASES = [("Mild", 20, 0, 0), ("Cold", -15, 20, 0), ("Rainy", 10, 10, 5)]

# Change one setting from Default. Weather tolerance always stays at 5.
# Columns: name, indoor preference, stair avoidance, remove stairs.
SETTINGS = [
    ("Default", 5, 0, False),
    ("Prefer outdoors", 0, 0, False),
    ("Prefer indoors", 10, 0, False),
    ("Avoid stairs", 5, 10, False),
    ("No stairs", 5, 0, True),
]


def distance_only_weight(current_node, next_node, edge_attributes):
    """Use edge length as cost. A* supplies all three arguments."""
    return edge_attributes["length"]


def route_totals(graph, path):
    """Keep missing routes separate from routes with zero distance."""
    if path is None:
        return {"distance_m": None, "outdoor_m": None, "stairs": None}
    return summarize(graph, path)


def run_case(graph, start_node, goal_node, weather_conditions, preferences):
    """Compare three searches with the same map and fixed settings."""
    # Like main.py, calculate each cost when the search asks for it.
    def weather_weight(current_node, next_node, edge_attributes):
        """Use the weather and preferences for this case."""
        multiplier = fuzzy.penalty(edge_attributes, weather_conditions, preferences)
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


def save_results_table(results):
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
    figure.text(0.5, 0.93, "Five trips in three made-up weather conditions. Stairs allowed.",
                ha="center", fontsize=10)
    figure.text(
        0.5, 0.10,
        "Added walk = weather-aware total minus distance-only total (before rounding).\n"
        "Default preferences: weather tolerance 5, indoor preference 5, stair avoidance 0.",
        ha="center", fontsize=9, linespacing=1.5
    )
    figure.subplots_adjust(left=0.02, right=0.98, top=0.90, bottom=0.04)
    figure.savefig(OUTPUT_FOLDER / "results_table.png", dpi=250)
    figure.savefig(OUTPUT_FOLDER / "results_table.pdf")
    plt.close(figure)


def save_route_example(graph, mild_path, cold_path):
    """Use the team's map drawing, then put the two saved maps side by side."""
    example_paths = [
        ("Mild: 20 C, dry", mild_path, OUTPUT_FOLDER / "route_mild.png"),
        ("Cold: -15 C, dry", cold_path, OUTPUT_FOLDER / "route_cold.png"),
    ]
    horizontal_positions = []
    vertical_positions = []
    for node in mild_path + cold_path:
        horizontal_positions.append(graph.nodes[node]["x"])
        vertical_positions.append(graph.nodes[node]["y"])

    written_directions = ["ME to NN: made-up Mild and Cold weather; default preferences."]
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
        "Made-up weather: mild wind 0 km/h; cold wind 20 km/h. Map: Carleton University.",
        ha="center", fontsize=9
    )
    figure.tight_layout(rect=(0, 0.08, 1, 0.93))
    figure.savefig(OUTPUT_FOLDER / "route_example.png", dpi=250)
    figure.savefig(OUTPUT_FOLDER / "route_example.pdf")
    plt.close(figure)
    directions_text = "\n".join(written_directions) + "\n"
    (OUTPUT_FOLDER / "directions.txt").write_text(directions_text, encoding="utf-8")


def save_checks(graph, results):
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

    # These four edge types cover the type/stairs inputs used by the fuzzy rules.
    smallest_penalty = math.inf
    outdoor_penalties = []
    shelter_preferences = {"weather_tolerance": 0, "indoor_preference": 10, "stair_avoidance": 0}
    for weather_name, temperature, wind_speed, rain in WEATHER_CASES:
        weather_conditions = {
            "wind_chill": wind_chill(temperature, wind_speed), "precipitation": rain,
        }
        for setting_name, indoor_preference, stair_avoidance, remove_stairs in SETTINGS:
            preferences = {
                "weather_tolerance": 5, "indoor_preference": indoor_preference,
                "stair_avoidance": stair_avoidance,
            }
            for edge_type in ["outdoor", "tunnel"]:
                for stairs in [0, 1]:
                    edge = {"type": edge_type, "stairs": stairs}
                    multiplier = fuzzy.penalty(edge, weather_conditions, preferences)
                    smallest_penalty = min(smallest_penalty, multiplier)
        outdoor_edge = {"type": "outdoor", "stairs": 0}
        outdoor_multiplier = fuzzy.penalty(outdoor_edge, weather_conditions, shelter_preferences)
        outdoor_penalties.append(outdoor_multiplier)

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
    checks = [
        "Weather inputs are made up. Route results come from the team's code.",
        f"A* and Dijkstra costs agree: {matching_costs}/{len(results)} settings.",
        f"No-stairs routes found with zero stairs: {stair_free_routes}/{accessible_cases}.",
        f"Penalties stay at least 1: {smallest_penalty >= 1} (minimum {smallest_penalty:.4f}).",
        "Penalty check covers all weather/settings and outdoor/tunnel edges with/without stairs.",
        f"Worse weather raises the outdoor penalty: {worse_weather_raises_penalty}.",
        "For this check, weather tolerance is 0 and indoor preference is 10.",
        f"Outdoor penalties (mild, cold, rainy): {outdoor_penalties[0]:.3f}, "
        f"{outdoor_penalties[1]:.3f}, {outdoor_penalties[2]:.3f}.",
        f"Both searches report no route in the made-up closure: {no_route_reported}.",
        "Closure check removes all Nicol connections on a copy of the no-stairs graph.",
        "Manual check: compare route_example.png with both source maps and directions.txt.",
        "Stair preference is a penalty. It does not guarantee fewer staircases on every trip.",
        "Weighted costs are scores. Distances are metres. Nodes processed are not running times.",
    ]
    (OUTPUT_FOLDER / "checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print("\n" + "=" * 78 + "\nCHECKS\n" + "=" * 78)
    print("\n".join(checks))


def main():
    """Run 15 cases, change one setting at a time, then save the report files."""
    graph = load_graph()
    accessible_graph = without_stairs(graph)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    results = []
    mild_example_path = None
    print("Weather is made up. Every search uses fixed weather and preferences.")
    print("A* and Dijkstra use weather costs. Distance-only uses edge lengths.")

    case_number = 0
    for start_node, goal_node in ROUTE_PAIRS:
        for weather_name, temperature, wind_speed, rain in WEATHER_CASES:
            case_number += 1
            weather_conditions = {
                "temperature": temperature, "wind_speed": wind_speed,
                "wind_chill": wind_chill(temperature, wind_speed), "precipitation": rain,
            }
            print("\n" + "=" * 78)
            print(f"CASE {case_number:02d}/15 | {start_node} -> {goal_node} | {weather_name}")
            print(f"{graph.nodes[start_node]['name']} to {graph.nodes[goal_node]['name']}")
            print(f"{temperature} C | wind {wind_speed} km/h | rain {rain} mm/h (made up)")
            print("-" * 78)
            print(f"{'Setting':<18} {'Total m':>9} {'Outdoor m':>10} {'Stairs':>7} "
                  f"{'A* nodes':>9} {'Dijkstra nodes':>15}")
            default_distance = None
            for setting_name, indoor_preference, stair_avoidance, remove_stairs in SETTINGS:
                preferences = {
                    "weather_tolerance": 5, "indoor_preference": indoor_preference,
                    "stair_avoidance": stair_avoidance,
                }
                search_graph = accessible_graph if remove_stairs else graph
                search_result, distance_path, path = run_case(
                    search_graph, start_node, goal_node, weather_conditions, preferences
                )
                result = {
                    "case": case_number, "start": start_node, "goal": goal_node,
                    "weather": weather_name, "weather_source": "made up",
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
                if start_node == "ME" and goal_node == "NN" and setting_name == "Default":
                    if weather_name == "Mild":
                        mild_example_path = path
                    elif weather_name == "Cold" and mild_example_path is not None:
                        if path is not None:
                            save_route_example(graph, mild_example_path, path)

    with (OUTPUT_FOLDER / "results.csv").open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    save_results_table(results)
    save_checks(graph, results)
    print(f"\nSaved results and figures in {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
