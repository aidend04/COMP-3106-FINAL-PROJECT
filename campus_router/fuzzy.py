DEFAULT_PREFS = {"weather_tolerance": 5, "indoor_preference": 5, "stair_avoidance": 0}


def triangle(x, a, b, c):
    """Triangular membership function.

    Returns a float in [0, 1]: 0 when x <= a or x >= c, 1 at x == b, and linear
    in between. (a == b or b == c gives a shoulder: 1 at that end.)
    """
    raise NotImplementedError


def penalty(edge, weather, prefs=DEFAULT_PREFS):
    """Mamdani fuzzy penalty for one edge.

    edge: the edge's attribute dict ("type", "tunnel", "stairs", "length").
    weather: dict from weather.py ("temperature", "wind_chill", "wind_speed",
        "precipitation").
    prefs: dict with "weather_tolerance", "indoor_preference" and
        "stair_avoidance", each from 0 to 10.

    Returns a float multiplier >= 1 (1 = no penalty). The edge's weight is
    edge["length"] * penalty(...).
    """
    raise NotImplementedError
