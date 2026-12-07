DEFAULT_PREFS = {"weather_tolerance": 5, "indoor_preference": 5, "stair_avoidance": 0}

# ---- Fuzzy sets: term -> (a, b, c) for triangle() ----------------------------------------
# A variable's range is from its lowest a to its highest c. Inputs outside it are clamped,
# so the shoulder sets at each end (a == b, or b == c) stay at 1 for extreme values.

# Wind chill in degrees C (range -30..20).
WIND_CHILL = {
    "cold": (-30, -30, -10),
    "cool": (-20, -5, 10),
    "mild": (0, 20, 20),
}

# Precipitation in mm/h (range 0..8). 1 mm/h is drizzle; 8+ is a downpour.
PRECIPITATION = {
    "dry": (0, 0, 1),
    "light": (0, 2, 5),
    "heavy": (2, 8, 8),
}

# All three user preferences use the same 0..10 sets.
PREFERENCE = {
    "low": (0, 0, 5),
    "medium": (0, 5, 10),
    "high": (5, 10, 10),
}

# Output: the penalty multiplier (range 1..3).
PENALTY = {
    "none": (1, 1, 1.2),
    "small": (1, 1.4, 1.8),
    "medium": (1.5, 2, 2.5),
    "large": (2, 3, 3),
}

# Which sets each fuzzy input uses. The keys match the weather and prefs dicts.
SETS = {
    "wind_chill": WIND_CHILL,
    "precipitation": PRECIPITATION,
    "weather_tolerance": PREFERENCE,
    "indoor_preference": PREFERENCE,
    "stair_avoidance": PREFERENCE,
}

# ---- Rules: (conditions, output term) ------------------------------------------------------
# All conditions in a rule are ANDed together. "edge" and "stairs" are crisp, not in SETS:
#   "edge": "outdoor" / "tunnel"  -> 1 if edge["type"] matches, else 0
#   "stairs": "yes" / "no"        -> 1 if edge["stairs"] > 0 (or == 0), else 0
# Every edge fires at least one rule, and the "none" rules hold the penalty near 1 when nothing
# is wrong. Without them, a rule that fires only weakly would still pull the centroid up to
# its set's centre.
RULES = [
    # Tunnels: no weather. Flat tunnels, and tunnel stairs for someone who doesn't mind them.
    ({"edge": "tunnel", "stairs": "no"}, "none"),
    ({"edge": "tunnel", "stairs": "yes", "stair_avoidance": "low"}, "none"),
    # Outdoors in good weather.
    ({"edge": "outdoor", "wind_chill": "mild", "precipitation": "dry"}, "none"),
    # Cold: the lower the weather tolerance, the bigger the penalty.
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "medium"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "low"}, "small"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "medium"}, "small"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "low"}, "large"),
    # Rain: same pattern as cold.
    (
        {"edge": "outdoor", "precipitation": "light", "weather_tolerance": "high"},
        "none",
    ),
    (
        {"edge": "outdoor", "precipitation": "light", "weather_tolerance": "medium"},
        "none",
    ),
    (
        {"edge": "outdoor", "precipitation": "light", "weather_tolerance": "low"},
        "small",
    ),
    (
        {"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "high"},
        "none",
    ),
    (
        {"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "medium"},
        "small",
    ),
    (
        {"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "low"},
        "large",
    ),
    # Indoor/outdoor preference. Someone who likes being outside gets a small penalty on
    # tunnels, not a discount on outdoor paths, so the penalty never goes below 1.
    ({"edge": "tunnel", "indoor_preference": "low"}, "small"),
    ({"edge": "outdoor", "indoor_preference": "high"}, "small"),
    # Stairs, indoors or out.
    ({"stairs": "yes", "stair_avoidance": "medium"}, "medium"),
    ({"stairs": "yes", "stair_avoidance": "high"}, "large"),
]


def triangle(x, a, b, c):
    """Triangular membership function.

    Returns a float in [0, 1]: 0 when x <= a or x >= c, 1 at x == b, and linear
    in between. (a == b or b == c gives a shoulder: 1 at that end.)
    """
    # Check the peak first. For a shoulder (a == b or b == c), the next test would
    # otherwise return 0 at the very point that should be 1.
    if x == b:
        return 1.0
    # Outside the triangle.
    if x <= a or x >= c:
        return 0.0
    # Rising edge from a up to b.
    if x < b:
        return (x - a) / (b - a)
    # Falling edge from b down to c.
    return (c - x) / (c - b)


def penalty(edge, weather, prefs=DEFAULT_PREFS, rules=RULES):
    """Mamdani fuzzy penalty for one edge.

    edge: the edge's attribute dict ("type", "tunnel", "stairs", "length").
    weather: dict from weather.py ("temperature", "wind_chill", "wind_speed",
        "precipitation").
    prefs: dict with "weather_tolerance", "indoor_preference" and
        "stair_avoidance", each from 0 to 10.
    rules: list of (conditions, term) rules to apply (default: our RULES).
        experts.py has other experts' rule lists to compare against ours.

    Returns a float multiplier >= 1 (1 = no penalty). The edge's weight is
    edge["length"] * penalty(...).
    """
    # 1. Fuzzify: turn each crisp input into a membership degree for every term,
    #    e.g. memberships["wind_chill"] = {"cold": 0.8, "cool": 0.2, "mild": 0.0}.
    memberships = {}
    for var, sets in SETS.items():
        value = weather[var] if var in weather else prefs.get(var, DEFAULT_PREFS[var])
        # Clamp to the variable's range (lowest a .. highest c) so extreme values
        # stay fully inside the shoulder set at that end instead of dropping to 0.
        low = min(abc[0] for abc in sets.values())
        high = max(abc[2] for abc in sets.values())
        value = max(low, min(high, value))
        memberships[var] = {term: triangle(value, *abc) for term, abc in sets.items()}

    # Edge type and stairs are crisp facts about the edge: membership is 1 or 0.
    is_outdoor = edge["type"] == "outdoor"
    has_stairs = edge.get("stairs", 0) > 0
    memberships["edge"] = {"outdoor": float(is_outdoor), "tunnel": float(not is_outdoor)}
    memberships["stairs"] = {"yes": float(has_stairs), "no": float(not has_stairs)}

    # 2. Rule strength: AND the conditions with min (Gödel t-norm, L12 slide 36).
    #    Rules with strength 0 don't contribute, so skip them.
    fired = []
    for conditions, term in rules:
        strength = min(memberships[var][value] for var, value in conditions.items())
        if strength > 0:
            fired.append((strength, PENALTY[term]))
    if not fired:
        return 1.0

    # 3-5. Clip, combine and defuzzify, sampling the output range 1..3 in steps of 0.01.
    #   Clip:    each fired rule's output set is cut off at its strength,
    #            min(strength, m_term(y)).
    #   Combine: m(y) is the max over all fired rules (Gödel s-norm, slide 39).
    #   Centre of area (slide 40): x* = sum(y * m(y)) / sum(m(y)).
    numerator = denominator = 0.0
    for i in range(201):
        y = 1 + i * 0.01
        m = max(min(strength, triangle(y, *abc)) for strength, abc in fired)
        numerator += y * m
        denominator += m
    if denominator == 0:
        return 1.0

    # Never below 1, so A*'s straight-line heuristic stays admissible. The centroid of
    # "none" is about 1.06 rather than 1, but every edge shares it, so only ratios matter.
    return max(1.0, numerator / denominator)
