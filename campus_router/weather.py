import json
import urllib.parse
import urllib.request

CARLETON = (45.3857, -75.6960)


def wind_chill(temp_c, wind_kmh):
    """Wind chill in degrees C (Environment Canada formula).

    Returns a float: 13.12 + 0.6215*T - 11.37*V**0.16 + 0.3965*T*V**0.16, or
    temp_c unchanged when the formula doesn't apply (temp_c > 10 or
    wind_kmh < 4.8).
    """
    raise NotImplementedError


def current_weather():
    """Current weather at Carleton from the Open-Meteo forecast API.

    Returns a dict:
      - "temperature": float, degrees C
      - "wind_chill": float, degrees C (from wind_chill)
      - "wind_speed": float, km/h
      - "precipitation": float, mm in the last hour
    """
    raise NotImplementedError


def historical_weather(date, hour):
    """Weather at Carleton at a past time, from the Open-Meteo archive API.

    date: "YYYY-MM-DD"; hour: 0-23, local time (America/Toronto).

    Returns the same dict as current_weather, for that hour.
    """
    raise NotImplementedError
