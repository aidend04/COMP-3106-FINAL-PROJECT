import json
import urllib.parse
import urllib.request

CARLETON = (45.3857, -75.6960)


def wind_chill(temp_c, wind_kmh):
    raise NotImplementedError


def current_weather():
    raise NotImplementedError


def historical_weather(date, hour):
    raise NotImplementedError
