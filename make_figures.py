"""Make the report's environment and method figures.

python make_figures.py

The route experiments are in run_experiments.py. This file makes the two figures that aren't
about routes: the campus graph and the membership functions. Both go in output/figures/.
"""

from pathlib import Path

import matplotlib.pyplot as plt

from campus_router import fuzzy
from campus_router.graph import load_graph
from campus_router.route_map import draw_graph


plt.switch_backend("Agg")  # Save figures without opening windows.

OUTPUT_FOLDER = Path(__file__).resolve().parent / "output" / "figures"


def save_environment_figure(graph, folder):
    """Save the whole campus graph on the map: the environment figure."""
    # Building ids are codes like "ML". Junction ids start with "J".
    buildings = [node for node in graph if not node.startswith("J")]
    plt.figure(figsize=(8, 8), dpi=200)
    # The map image covers more of campus than the graph, so zoom in on the academic core.
    # draw_graph saves the picture, so the title and the zoom have to be set first.
    horizontal_positions = [graph.nodes[node]["x"] for node in graph]
    vertical_positions = [graph.nodes[node]["y"] for node in graph]
    plt.xlim(min(horizontal_positions) - 40, max(horizontal_positions) + 40)
    plt.ylim(max(vertical_positions) + 40, min(vertical_positions) - 40)  # Image y runs down.
    plt.title(f"Campus graph: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} "
              f"edges, {len(buildings)} buildings")
    draw_graph(graph, folder / "campus_graph.png")


def save_membership_figure(folder):
    """Save the triangular membership functions of all four fuzzy variables, one per panel."""
    variables = [
        ("Wind chill (C)", fuzzy.WIND_CHILL),
        ("Precipitation (mm/h)", fuzzy.PRECIPITATION),
        ("Preference (0-10)", fuzzy.PREFERENCE),
        ("Penalty multiplier", fuzzy.PENALTY),
    ]
    figure, axes = plt.subplots(2, 2, figsize=(8, 6))
    for axis, (name, sets) in zip(axes.flat, variables):
        # A variable's range runs from its lowest a to its highest c (see fuzzy.py).
        low = min(a for a, _, _ in sets.values())
        high = max(c for _, _, c in sets.values())
        xs = [low + (high - low) * i / 200 for i in range(201)]
        for term, (a, b, c) in sets.items():
            axis.plot(xs, [fuzzy.triangle(x, a, b, c) for x in xs], label=term)
        axis.set_xlabel(name)
        axis.set_ylabel("Membership")
        axis.set_ylim(0, 1.05)
        axis.legend(fontsize=8)
    figure.tight_layout()
    figure.savefig(folder / "membership_functions.png", dpi=250)
    figure.savefig(folder / "membership_functions.pdf")
    plt.close(figure)


def main():
    """Make both figures in output/figures/."""
    graph = load_graph()
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    save_environment_figure(graph, OUTPUT_FOLDER)
    save_membership_figure(OUTPUT_FOLDER)
    print(f"Saved figures in {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
