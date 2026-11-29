import json
import urllib.error
import urllib.parse
import urllib.request

CARLETON = (45.3857, -75.6960)

# Open-Meteo variables requested by both the forecast and archive APIs.
FIELDS = "temperature_2m,precipitation,wind_speed_10m"


def wind_chill(temp_c, wind_kmh):
    """Wind chill in degrees C (Environment Canada formula).

    Returns a float: 13.12 + 0.6215*T - 11.37*V**0.16 + 0.3965*T*V**0.16, or
    temp_c unchanged when the formula doesn't apply (temp_c > 10 or
    wind_kmh < 4.8).
    """
    # The formula is only defined for cold, windy conditions.
    if temp_c > 10 or wind_kmh < 4.8:
        return temp_c
    v = wind_kmh**0.16
    return 13.12 + 0.6215 * temp_c - 11.37 * v + 0.3965 * temp_c * v


def _fetch(url, params):
    """GET url with the Carleton location and local timezone added, return parsed JSON."""
    params = {
        "latitude": CARLETON[0],
        "longitude": CARLETON[1],
        "timezone": "America/Toronto",
        **params,
    }
    with urllib.request.urlopen(
        url + "?" + urllib.parse.urlencode(params), timeout=10
    ) as response:
        return json.load(response)


def _weather_dict(temperature, wind_speed, precipitation):
    """The dict returned by current_weather and historical_weather."""
    return {
        "temperature": temperature,
        "wind_chill": wind_chill(temperature, wind_speed),
        "wind_speed": wind_speed,
        "precipitation": precipitation,
    }


def current_weather():
    """Current weather at Carleton from the Open-Meteo forecast API.

    Returns a dict:
      - "temperature": float, degrees C
      - "wind_chill": float, degrees C (from wind_chill)
      - "wind_speed": float, km/h
      - "precipitation": float, mm/h (the last 15 minutes' total, times 4)
    """
    current = _fetch("https://api.open-meteo.com/v1/forecast", {"current": FIELDS})[
        "current"
    ]
    # "current" values cover a 15-minute interval, so scale precipitation to mm/h
    # to match the hourly archive data and the fuzzy sets.
    return _weather_dict(
        current["temperature_2m"],
        current["wind_speed_10m"],
        current["precipitation"] * 4,
    )


def historical_weather(date, hour):
    """Weather at Carleton at a past time, from the Open-Meteo archive API.

    date: "YYYY-MM-DD"; hour: 0-23, local time (America/Toronto).

    Returns the same dict as current_weather, for that hour.
    Raises ValueError if the archive has no data for that hour yet.
    """
    try:
        hourly = _fetch(
            "https://archive-api.open-meteo.com/v1/archive",
            {"start_date": date, "end_date": date, "hourly": FIELDS},
        )["hourly"]
    except urllib.error.HTTPError as e:
        # The archive answers 400 for future dates and badly formatted ones.
        raise ValueError(f"No archived weather for {date}: {e}") from e
    # Each hourly list has one value per local hour of the day, so index by hour.
    temperature = hourly["temperature_2m"][hour]
    wind_speed = hourly["wind_speed_10m"][hour]
    precipitation = hourly["precipitation"][hour]  # already a one-hour total (mm/h)

    # Hours the archive has no data for come back as None.
    if None in (temperature, wind_speed, precipitation):
        raise ValueError(f"No archived weather for {date} at {hour}:00 yet.")
    return _weather_dict(temperature, wind_speed, precipitation)
