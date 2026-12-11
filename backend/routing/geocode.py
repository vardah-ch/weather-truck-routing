"""
Geocoding integration with Nominatim (OpenStreetMap).
Respects rate limit: 1 request/second.
"""

import requests
from time import time, sleep
from django.core.cache import cache

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "WeatherTruckRouting/1.0"
RATE_LIMIT_DELAY = 1.0  # seconds between requests

_last_request_time = 0


def _rate_limit():
    """Enforce 1 request/second rate limit."""
    global _last_request_time
    elapsed = time() - _last_request_time
    if elapsed < RATE_LIMIT_DELAY:
        sleep(RATE_LIMIT_DELAY - elapsed)
    _last_request_time = time()


def geocode(query):
    """
    Geocode a location query (address or city name).
    Returns (lat, lon, name) or raises ValueError.

    Results are cached for 10 minutes.
    """
    cache_key = f"geocode:{query}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    _rate_limit()

    response = requests.get(
        NOMINATIM_URL,
        params={
            "q": query,
            "format": "json",
            "limit": 1,
        },
        headers={"User-Agent": USER_AGENT},
        timeout=10,
    )
    response.raise_for_status()

    results = response.json()
    if not results:
        raise ValueError(f"Location not found: {query}")

    result = results[0]
    lat = float(result["lat"])
    lon = float(result["lon"])
    name = result.get("display_name", query)

    result_tuple = (lat, lon, name)
    cache.set(cache_key, result_tuple, 600)  # 10 minutes

    return result_tuple
