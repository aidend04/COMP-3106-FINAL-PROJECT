"""Two "experts" to compare against our own rules (proposal feedback).

There is no ground truth for the "right" route, so we compare the routes our system picks
with the routes picked by two other experts: one who thinks weather barely matters, and
one who thinks bad weather matters for everyone. Each expert is just a different list of
rules, in the same format as fuzzy.RULES, run through the same fuzzy.penalty().
"""

from . import fuzzy

# Both experts copy fuzzy.RULES and change ONLY the output term of the 12 cold/rain rules
# (the ones with "wind_chill": "cool"/"cold" or "precipitation": "light"/"heavy").
# The other 7 rules (tunnels, mild & dry, indoor preference, stairs) stay exactly the same,
# so the experts only disagree about the weather.
#
# Output terms for the 12 weather rules (weather_tolerance high / medium / low):
#
#   outdoor, when it's...   TOLERANT              OURS (fuzzy.RULES)     SENSITIVE
#   cool                    none / none / none    none / none / small    small / small / medium
#   cold                    none / none / small   none / small / large   medium / large / large
#   light rain              none / none / none    none / none / small    small / small / medium
#   heavy rain              none / none / small   none / small / large   medium / large / large

# "Weather barely matters": only the least tolerant users in cold or heavy rain get a
# (small) penalty.
TOLERANT_RULES = [
    ({"edge": "tunnel", "stairs": "no"}, "none"),
    ({"edge": "tunnel", "stairs": "yes", "stair_avoidance": "low"}, "none"),
    ({"edge": "outdoor", "wind_chill": "mild", "precipitation": "dry"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "medium"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "low"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "medium"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "low"}, "small"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "medium"}, "none"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "low"}, "none"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "high"}, "none"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "medium"}, "none"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "low"}, "small"),
    ({"edge": "tunnel", "indoor_preference": "low"}, "small"),
    ({"edge": "outdoor", "indoor_preference": "high"}, "small"),
    ({"stairs": "yes", "stair_avoidance": "medium"}, "medium"),
    ({"stairs": "yes", "stair_avoidance": "high"}, "large"),
]

# "Bad weather matters for everyone": even a user with tolerance 10 gets a penalty in the
# cold or heavy rain.
SENSITIVE_RULES = [
    ({"edge": "tunnel", "stairs": "no"}, "none"),
    ({"edge": "tunnel", "stairs": "yes", "stair_avoidance": "low"}, "none"),
    ({"edge": "outdoor", "wind_chill": "mild", "precipitation": "dry"}, "none"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "high"}, "small"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "medium"}, "small"),
    ({"edge": "outdoor", "wind_chill": "cool", "weather_tolerance": "low"}, "medium"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "high"}, "medium"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "medium"}, "large"),
    ({"edge": "outdoor", "wind_chill": "cold", "weather_tolerance": "low"}, "large"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "high"}, "small"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "medium"}, "small"),
    ({"edge": "outdoor", "precipitation": "light", "weather_tolerance": "low"}, "medium"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "high"}, "medium"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "medium"}, "large"),
    ({"edge": "outdoor", "precipitation": "heavy", "weather_tolerance": "low"}, "large"),
    ({"edge": "tunnel", "indoor_preference": "low"}, "small"),
    ({"edge": "outdoor", "indoor_preference": "high"}, "small"),
    ({"stairs": "yes", "stair_avoidance": "medium"}, "medium"),
    ({"stairs": "yes", "stair_avoidance": "high"}, "large"),
]

# Every expert's rules by name: main.py's --expert picks one (default "baseline").
EXPERTS = {
    "baseline": fuzzy.RULES,
    "tolerant": TOLERANT_RULES,
    "sensitive": SENSITIVE_RULES,
}
