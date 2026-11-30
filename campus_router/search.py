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
    Edge costs must be finite and nonnegative. The heuristic must be finite,
    nonnegative, and never overestimate the remaining cost. The graph and
    cost settings must stay fixed during the search. This function leaves
    G unchanged.

    Returns a tuple (path, cost, nodes_expanded):
      - path: list of node ids from start to goal (inclusive), or None if no
        route exists
      - cost: float, the total weight of path (math.inf if there's no route)
      - nodes_expanded: int, how many nodes were taken off the frontier,
        including the goal and any nodes processed again after an improvement
    If start == goal, returns ([start], 0.0, 1).
    Raises ValueError if start or goal is not in G.
    """
    # 1. Setup: check the endpoints and prepare the search.
    if start not in G:
        raise ValueError(f"Unknown start node: {start!r}")
    if goal not in G:
        raise ValueError(f"Unknown goal node: {goal!r}")

    if start == goal:
        return [start], 0.0, 1 # one node, no edges, one expansion

    if heuristic is None:
        heuristic = straight_line(G, goal)

    # Keys: pending node IDs. Values: estimated total costs g(n) + h(n).
    frontier = {start: heuristic(start)}

    # Keys: discovered node IDs.
    # Values: cheapest actual costs g(n) from start found so far.
    best_costs = {start: 0.0}

    # Keys: discovered node IDs other than start.
    # Values: previous node IDs on their cheapest known routes.
    previous_nodes = {}
    nodes_expanded = 0

    while len(frontier) > 0:
        # 2. Choose the next node: find the smallest estimated total cost.
        current_node = None
        lowest_estimated_cost = math.inf
        for frontier_node in frontier:
            estimated_total_cost = frontier[frontier_node]
            if (
                current_node is None
                or estimated_total_cost < lowest_estimated_cost
            ):
                current_node = frontier_node
                lowest_estimated_cost = estimated_total_cost

        del frontier[current_node]
        nodes_expanded += 1

        # 3. Check the goal: return the route if we have reached it.
        if current_node == goal:
            # Follow parent links backwards, then reverse the route.
            path = [goal]
            path_node = goal
            while path_node != start:
                path_node = previous_nodes[path_node]
                path.append(path_node)
            path.reverse()

            total_cost = best_costs[goal]
            return path, total_cost, nodes_expanded

        # 4. Examine neighbours and calculate the cost through this node.
        current_cost = best_costs[current_node]
        for neighbour_node in G.neighbors(current_node):
            edge_attributes = G[current_node][neighbour_node]
            edge_cost = weight(current_node, neighbour_node, edge_attributes)
            cost_through_current_node = current_cost + edge_cost

            # 5. Update better routes, including the first route to a node.
            # A discovered node's cheapest route may not be known yet.
            # Replace its stored route only when this one is cheaper.
            if (
                neighbour_node not in best_costs
                or cost_through_current_node < best_costs[neighbour_node]
            ):
                best_costs[neighbour_node] = cost_through_current_node
                previous_nodes[neighbour_node] = current_node
                remaining_estimate = heuristic(neighbour_node)
                estimated_total_cost = (
                    cost_through_current_node + remaining_estimate
                )

                # Reinsert improved nodes even if they were processed before.
                frontier[neighbour_node] = estimated_total_cost

    return None, math.inf, nodes_expanded # No route exists


def dijkstra(G, start, goal, weight):
    """Dijkstra's algorithm: A* with a heuristic of 0.
       We use Dijkstra to compare route costs and nodes expanded with A* for testing.
       Setting the heuristic to zero makes it choose using only the cost so far.

    Returns the same (path, cost, nodes_expanded) tuple as a_star.
    """
    def zero_heuristic(node):
        return 0.0

    # With h(n) = 0, A* chooses the smallest actual cost g(n).
    return a_star(G, start, goal, weight, heuristic=zero_heuristic)


def summarize(G, path):
    """Totals for a route.

    Returns a dict:
      - "distance_m": float, sum of edge lengths along path
      - "outdoor_m": float, sum of lengths of the "outdoor" edges
      - "stairs": int, number of staircases; a run of consecutive stair edges
        counts as one
    A path of one node gives all zeros.
    Assumes path is a valid route. The caller handles path=None.
    """
    # 1. Start with zero totals and no previous stair edge.
    total_distance = 0.0
    outdoor_distance = 0.0
    staircase_count = 0
    previous_edge_had_stairs = False

    # 2. Read each connection along the route.
    for path_index in range(len(path) - 1):
        current_node = path[path_index]
        next_node = path[path_index + 1]
        edge_attributes = G[current_node][next_node]
        edge_length = edge_attributes["length"]

        total_distance += edge_length
        if edge_attributes["type"] == "outdoor":
            outdoor_distance += edge_length

        # 3. Count stairs only when a new run begins.
        current_edge_has_stairs = edge_attributes["stairs"] > 0
        if current_edge_has_stairs and not previous_edge_had_stairs:
            staircase_count += 1
        previous_edge_had_stairs = current_edge_has_stairs

    return {
        "distance_m": total_distance,
        "outdoor_m": outdoor_distance,
        "stairs": staircase_count,
    }
