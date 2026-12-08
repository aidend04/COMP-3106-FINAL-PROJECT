# Carleton Map Routing (COMP 3106 final project)

Campus route planner: A* search over a graph of Carleton's tunnels and outdoor walkways,
with edge weights from a Mamdani fuzzy system (weather + user preferences).
The route is drawn on top of a screenshot of the campus map.

AI use is cited in [AI-USE.md](AI-USE.md).

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m pytest
```

## Usage

```powershell
python main.py START GOAL [options]
```

`START` and `GOAL` are building codes (uppercase), listed under "What's in campus.json":
`AA`, `AP`, `AR`, `AT`, `CB`, `DT`, `HP`, `HS`, `LA`, `ME`, `ML`, `NI`, `NN`, `PA`, `RB`,
`SA`, `SC`, `TB`. It prints step-by-step directions and the route's totals, then shows the
route over the campus map (close the window to finish).

| Option | Meaning |
|---|---|
| `--date YYYY-MM-DD --hour H` | use past weather at that hour (both needed). Without them, the current weather is used, which needs internet |
| `--weather-tolerance 0-10` | lower = more bothered by cold and rain (default 5) |
| `--indoor-preference 0-10` | higher = prefers tunnels (default 5) |
| `--stair-avoidance 0-10` | higher = avoids stairs more (default 0) |
| `--accessible` | remove every edge with stairs |
| `--expert baseline/tolerant/sensitive` | whose fuzzy rules to use (default `baseline`, our rules; see `experts.py`) |
| `--compare` | also run Dijkstra and print both costs and nodes expanded |
| `--file route.png` | save the route image instead of showing it |

Examples, using three days whose weather we checked:

```powershell
python main.py ML HS --date 2025-04-24 --hour 13                         # mild: short outdoor route
python main.py ML HS --date 2025-02-01 --hour 9 --weather-tolerance 2    # cold: switches to tunnels
python main.py NI RB --date 2025-09-22 --hour 9 --compare                # rainy, A* vs Dijkstra
python main.py PA RB --date 2025-04-24 --hour 13 --accessible            # no stairs: goes outside
python main.py ML HS --date 2025-02-01 --hour 9 --expert tolerant        # same trip, another expert
```

## Layout

```
data/
  campus_map.png       background the route is drawn on (tunnels shown in red)
  tunnel_map.png       Carleton's tunnel map: which buildings each tunnel connects, stairs
  campus.json          the graph: 224 nodes, 305 edges (see "What's in campus.json")
campus_router/
  graph.py             load campus.json into networkx; accessible mode (remove stairs)
  search.py            A*, Dijkstra, route totals
  fuzzy.py             Mamdani system: penalty(edge, weather, prefs, rules) >= 1
  experts.py           two other experts' rule lists (tolerant, sensitive) to compare with ours
  weather.py           Open-Meteo: current and historical weather
  route_map.py         draw the route over campus_map.png (matplotlib)
main.py                command line that ties it together, and written directions
run_experiments.py     run the proposal's cases and save results and figures
tools/make_graph.py    click on the map to edit campus.json
tests/test_search.py   tests (see "Testing and validation")
```

What the functions agree on, so they fit together:

| Function | Returns |
|---|---|
| `graph.load_graph(path)` | `nx.Graph`. `G.graph["image"]` (path to campus_map.png), `G.graph["metres_per_pixel"]`; nodes have `name, x, y`; edges have `type, tunnel, stairs, length` (metres) |
| `graph.distance_m(G, u, v)` | straight-line metres between two nodes: pixel distance x `metres_per_pixel` |
| `graph.without_stairs(G)` | a copy of `G` with every edge with `stairs > 0` removed |
| `search.straight_line(G, goal)` | a function that takes a node and returns its straight-line distance to the goal in metres |
| `search.a_star(G, start, goal, weight, heuristic=None)` | `(path, cost, nodes_expanded)`: route, total weighted cost, and number of nodes processed. `weight(u, v, edge)` gives a connection's cost. No route returns `None` for the path and `math.inf` for the cost |
| `search.dijkstra(G, start, goal, weight)` | the same three outputs as A*. Uses a zero estimate to compare route costs and nodes processed |
| `search.summarize(G, path)` | a dictionary with `distance_m` (total distance in metres), `outdoor_m` (outdoor distance in metres), and `stairs` (staircase count). Consecutive stair segments count as one staircase |
| `fuzzy.penalty(edge, weather, prefs, rules=RULES)` | multiplier >= 1. Edge weight = `length * penalty`. `rules` defaults to our `RULES` |
| `experts.EXPERTS` | `{"baseline": fuzzy.RULES, "tolerant": [...], "sensitive": [...]}`: rule lists to pass as `rules` |
| `weather.current_weather()` / `historical_weather(date, hour)` | `{"temperature", "wind_chill", "wind_speed", "precipitation"}` |
| `route_map.draw_route(G, path, out_file)` | shows the route over the map (green outdoor, orange tunnel, purple stairs); saves it if `out_file` is given |
| `route_map.draw_graph(G, out_file)` | draws and saves the whole graph over the map, coloured the same way |
| `main.directions(G, path)` | list of strings, one per step. Merge consecutive edges of the same kind, and start a new step at each building and each run of stairs |

## Experts

There is no ground truth for the "right" route, so (following the proposal feedback) we
compare our rules with two other experts' rules. Both copy our 19 `RULES` and change only the
outputs of the 12 cold/rain rules, so they disagree with us only about the weather:

| Expert | View | Outdoor/tunnel penalty in the cold, default preferences |
|---|---|---|
| `tolerant` | weather barely matters: only the least tolerant users get a small penalty | 1.00 |
| `baseline` (ours) | the lower the user's tolerance, the bigger the penalty | 1.32 |
| `sensitive` | bad weather matters for everyone, even at tolerance 10 | 2.50 |

All three agree on mild days. The full table of rule outputs is at the top of
[campus_router/experts.py](campus_router/experts.py).

## Testing and validation

Two levels: **tests** check the code is correct, and **validation** shows the planner does
what the proposal promises (the tables in the report).

### 1. Tests (`python -m pytest`, offline, run them all the time)

[tests/test_search.py](tests/test_search.py) has the test names and what each checks:

| Proposal check | Test |
|---|---|
| A* and Dijkstra find equal weighted costs | `test_a_star_matches_dijkstra` (every pair, two weightings) |
| Heuristic is admissible | `test_heuristic_never_overestimates` |
| Multipliers stay at least 1 | `test_penalty_at_least_one` |
| Worse weather raises outdoor penalties for users who prefer shelter | `test_worse_weather_raises_outdoor_penalty` |
| No-stairs routes contain zero stairs | `test_no_stairs_mode_avoids_stairs`, `test_campus_no_stairs_routes_have_zero_stairs` |
| Report when no allowed route exists | `test_no_route` |
| The real graph is usable | `test_campus_graph_connected`, `test_campus_all_buildings_reachable_without_stairs` |

The first group uses a tiny made-up graph, so the right answer is known by hand. The
`test_campus_*` ones load the real `data/campus.json`.

### 2. Validation (once everything works; results go in the report)

**Experiments** (keep everything else fixed and change one thing at a time):

1. **15 weather cases:** 5 pairs x 3 weathers with default preferences. For each, compare
   our route with the distance-only route (penalty = 1) under the same stair setting.
   Table columns: total distance, outdoor distance, staircases.
2. **Preferences:** on the same pairs and weather, `indoor_preference` 0 vs 10 (compare
   outdoor distance), and `stair_avoidance` 0 vs 10 (compare staircases).
3. **Accessible mode:** every pair with `--accessible`: zero staircases, and the extra
   distance it costs.
4. **A* vs Dijkstra:** same weighted cost on every case (`--compare`). Compare how many
   nodes each search processes.
5. **Experts:** the 15 weather cases again with `--expert tolerant` and `--expert sensitive`,
   compared with ours (outdoor distance and whether the route changes).
6. **By eye:** look at the route images against the campus/tunnel maps, and check the
   written directions describe the route that was drawn.

What we expect: in mild weather routes match the distance-only ones; in cold or rain, users
who prefer shelter switch to tunnels for small detours; with `--accessible`, `PA` -> `RB`
goes outside; in cold or rain the tolerant expert stays outside more and the sensitive
expert less than ours.

### Run the experiments

```powershell
python run_experiments.py                  # made-up weather, no internet needed
python run_experiments.py --real-weather   # real hours from the Open-Meteo archive
```

Runs five trips (ML-NI, NI-RB, TB-ML, PA-RB, ME-NN) in mild, cold and rainy weather
(15 cases), then changes one setting at a time from Default: indoor preference (0 or 10),
weather tolerance (0 or 10), stair avoidance 10, and no stairs. Costs are calculated during
search, just like `main.py`. The made-up weather is 20 C dry, -15 C with 20 km/h wind, and
10 C with 5 mm/h of rain. The real hours are 2025-09-02 10:00 (21.9 C, dry), 2025-02-01 9:00
(-19.1 C) and 2025-09-22 9:00 (17.2 C, 6.8 mm/h). It also runs the same 15 cases once per
expert (baseline, tolerant, sensitive) with the Default preferences.

Files go in `output/experiments/` (or `output/experiments/real_weather/` with
`--real-weather`, so the two runs don't overwrite each other):

- `results.csv`: distances, staircases, costs, settings, and nodes processed for every run.
- `results_table.png` and `.pdf`: the 15 weather cases in a table for the report.
- `preference_table.csv`: the one-setting-at-a-time results in cold weather (outdoor metres
  for the indoor and tolerance settings, staircases for the stair settings).
- `experts_results.csv`: every expert run (5 trips x 3 weathers x 3 experts = 45 rows).
- `experts_table.csv`: one row per weather and expert, with total outdoor metres, total added
  distance and trips changed over the five trips.
- `route_example.png` and `.pdf`: Mackenzie to Nideyinan in mild versus cold weather.
- `route_mild.png` and `route_cold.png`: the two maps in that figure.
- `route_<start>_<goal>_cold.png` and `directions_cold.txt`: every trip's Default route in
  cold weather, for checking by eye against `data/campus_map.png` and `data/tunnel_map.png`.
- `directions.txt` and `checks.txt`: the example's directions and the check results (A* =
  Dijkstra, no-stairs routes have 0 staircases, penalty >= 1 over a grid of all inputs,
  worse weather raises the outdoor penalty, no route is reported when a building is cut off,
  how often the experts agree, and whether outdoor metres go tolerant >= baseline >= sensitive).

`distance_change_from_default_m` compares a setting with Default in the same case.
`extra_distance_vs_shortest_m` compares it with the distance-only route.
Positive means more walking. Negative means less walking.
`output/` is already ignored by Git.

### Make the other report figures

```powershell
python make_figures.py
```

Saves to `output/figures/`:

- `campus_graph.png`: the whole graph on the map (outdoor, tunnel and stair edges, and the
  18 buildings).
- `membership_functions.png` and `.pdf`: the triangles for wind chill, precipitation, the
  preferences and the penalty.

## What's in campus.json

The graph covers the **academic core** only: the area between Library Rd, Campus Ave and
University Dr.

- **18 buildings**, one node each, with the campus map's building codes as ids:
  `AA` Architecture, `AP` Azrieli Pavilion, `AR` ARISE, `AT` Azrieli Theatre, `CB` Canal,
  `DT` Dunton Tower, `HP` Herzberg, `HS` Health Sciences, `LA` Loeb, `ME` Mackenzie,
  `ML` MacOdrum Library, `NI` Nicol, `NN` University Centre, `PA` Paterson Hall,
  `RB` Richcraft, `SA` Southam, `SC` Steacie, `TB` Tory. Every other node is a junction or
  bend named `J1`, `J2`, ...
- **Tunnels A, D, E, F, G** (30 nodes), traced along the red lines on `campus_map.png`, with
  the connections from `tunnel_map.png`. Tunnel A stops at Nicol; B (residences) and C (east
  side) are outside the core. Three tunnel edges have no letter: the steep ramp from
  University Centre to Azrieli Theatre, the Tory <-> University Centre (Level 4) link, and
  the stairs between Tunnels F and G.
- **Outdoor walkways** (about 190 nodes) come from OpenStreetMap's footpaths and campus
  roads, projected onto `campus_map.png`, so they follow the walkways drawn on the map.
  Each is simplified to its junctions and bends. Each building connects to the nearest
  walkway (and a second one on another side when there's one close by): that's where a
  route moves between inside and outside.
- **Stairs (15 edges):** 2 in the tunnels (the F-G stairs, and Mackenzie's stair-only
  tunnel entrance) and 13 outdoor step segments from OpenStreetMap. See "Stairs".
- **Scale:** 0.926 m per pixel, fitted from the real coordinates of 21 buildings
  (OpenStreetMap). The map's scale is the same horizontally and vertically.

Walkway junctions are named after their street when OpenStreetMap has one
("University Drive", "Library Road", ...) and "walkway" otherwise, so step-by-step
directions should merge consecutive outdoor edges into one "walk outside" step.

Left out on purpose:
- the **exits to exterior**: every building already connects inside and outside;
- the two **unlabelled symbols** next to University Centre on the tunnel map, and
  Kailash Mital Theatre / Stage Exits (part of Southam Hall).

## Editing campus.json

```powershell
python tools/make_graph.py
```

opens `campus_map.png` with the graph drawn on top (blue = tunnel, green = outdoor,
dashed = stairs; junctions are small dots). Every change is saved to `campus.json` straight
away (Ctrl+Z undoes). The full controls are at the top of
[tools/make_graph.py](tools/make_graph.py). In short:

- **Add a point:** click an empty spot. Give buildings their campus-map code as the id;
  leave the id blank for junctions.
- **Connect points:** click one point to select it, then click another. Clicking empty
  space while a point is selected adds a new point and connects it, so you can trace a path
  click by click. Esc stops.
- **Edge kind:** press a tunnel letter (`a`-`g`) or `o` for outdoor before connecting.
  Press `s` right before an edge that has stairs.
- **Delete:** right-click a point or an edge.
- **Scale:** press `m`, click two spots, and type their real distance in metres.

Only one edge can join the same two points; the tool ignores a second one.

The file looks like this, and can also be edited by hand:

```json
{"id": "TB", "name": "Tory Building", "x": 497, "y": 672}
{"from": "J7", "to": "TB", "type": "tunnel", "tunnel": "E", "stairs": 0}
```

## Stairs

**Assumption:** every building is accessible from the outside, and moving inside a building
(including changing floors) is accessible. So stairs only appear on paths: in the tunnels
(from the tunnel map) and outdoors (from OpenStreetMap).

1. **Stairs between tunnels:** the stair segment between Tunnel F (by Tory) and Tunnel G,
   drawn as its own edge.
2. **Stair-entry-only buildings:** entering these from the tunnel needs stairs, so the
   short edge from the tunnel junction to the building node has stairs. In the core that's
   only Mackenzie. In accessible mode it's still reachable from outside.

3. **Outdoor steps:** the 13 step segments OpenStreetMap maps in the core (2-20 m each,
   mostly around Paterson Hall and the Quad, south-east of Tory, Azrieli Theatre, Dunton
   Tower and Nicol) have `"stairs": 1`.

In accessible mode all 18 buildings are still reachable. Four dead-end walkway points can
only be reached by steps, so they're cut off in that mode (none of them is a building).

## The tunnels (from `data/tunnel_map.png`)

Buildings are listed in order along each tunnel. **Terminal** means the tunnel ends there.

| Tunnel | Runs | Buildings along it |
|---|---|---|
| **A** (grey) | University Centre → Nicol → Maintenance | University Centre Level 1 (terminal); an unlabelled stair-entry-only building; Architecture Building; branch north to Canal Building and Mackenzie Building (stair entry only); Nicol Building (terminal, Tunnel B starts here); under the O-Train line; Maintenance Building; joins Tunnel C |
| **B** (green) | Nicol → Leeds House | Nicol Building (terminal); Minto CASE; branch to Frontenac House, Lanark House, Renfrew House (stair entry only) and Prescott House; Lennox-Addington House; Glengarry House and Residence Commons; Russell Grenville House (stair entry only); St. Patrick's Building and Stormont Dundas House; exit to exterior; Leeds House (terminal) |
| **C** (pink) | Athletics → Robertson Hall | Athletics: Alumni Hall, Fieldhouse, Ice House (terminal); exit to exterior; Tunnel A joins; Carleton Technology & Training Centre; Nesbitt Biology Building; P9 parking (stair entry only); Robertson Hall (terminal) |
| **D** (red) | University Centre → Richcraft Hall | University Centre Level 1 (terminal); an unlabelled building; Health Sciences Building and Steacie Building (both with exits to exterior); Tunnel G joins; Herzberg Laboratories (exit to exterior); Steacie Building (second entrance, exit to exterior); Richcraft Hall (terminal) |
| **E** (purple) | Tory → MacOdrum | Tory Building (terminal; also linked to University Centre Level 4); Azrieli Theatre; Tunnel F and the steep ramp from University Centre join; exit to exterior; Azrieli Pavilion; Dunton Tower; exit to exterior; MacOdrum Library; turns south and joins Tunnel F |
| **F** (yellow) | Azrieli → Loeb | starts at Tunnel E by the Azrieli buildings; Tory Building; **stairs** down to Tunnel G; exit to exterior; Paterson Hall; Tunnel E joins; Stage Exits Only; MacOdrum Library (ML) with exit to exterior; Southam Hall; turns south; Southam Hall, Kailash Mital Theatre; Loeb Building (terminal) |
| **G** (blue) | Loeb → Tunnel D | Loeb Building (terminal; VSIM / HCI / SSRB attached); ARISE; **stairs** up to Tunnel F; joins Tunnel D between Health Sciences/Steacie and Herzberg |

Notes:
- **The steep ramp** from University Centre Level 1 down to E/F is a ramp (confirmed), so it
  has no stairs and accessible routes can use it.
- **Two unlabelled symbols** next to University Centre (a stair-entry-only one on Tunnel A,
  a regular one on Tunnel D) are taken to be extra University Centre entrances. They aren't
  separate nodes: University Centre is already reachable from both tunnels without stairs.
