"""
Weather data integration with Open-Meteo forecast API (no key required).
Batches multiple coordinates in one request for efficiency.
"""

import requests
from datetime import datetime, timedelta
from django.core.cache import cache

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather_for_checkpoints(checkpoints, departure_dt):
    """
    Fetch weather for a list of checkpoints at their estimated arrival times.

    Args:
        checkpoints: List of dicts with 'lat', 'lon', 'eta_datetime'
        departure_dt: datetime of departure (for validation and cache)

    Returns:
        List of dicts with keys: 'wind_mph', 'rain_in_hr', 'snowfall_in_hr'
        One dict per checkpoint in the same order.
    """
    if not checkpoints:
        return []

    # Validate departure is within forecast window (0-7 days from now)
    now = datetime.utcnow()
    days_ahead = (departure_dt.date() - now.date()).days
    if days_ahead < 0 or days_ahead > 7:
        raise ValueError(
            f"Departure must be within 7 days. Requested: {departure_dt.date()}, "
            f"today: {now.date()}"
        )

    # Batch fetch by unique lat/lon pairs
    unique_coords = {}
    for i, cp in enumerate(checkpoints):
        key = (cp["lat"], cp["lon"])
        if key not in unique_coords:
            unique_coords[key] = []
        unique_coords[key].append((i, cp))

    # Fetch weather for each unique location
    all_weather = {}
    for (lat, lon), points in unique_coords.items():
        weather = _fetch_location_weather(lat, lon, departure_dt)
        all_weather[(lat, lon)] = weather

    # Interpolate to each checkpoint's ETA
    results = [None] * len(checkpoints)
    for (lat, lon), points in unique_coords.items():
        weather_data = all_weather[(lat, lon)]
        for idx, cp in points:
            eta = cp["eta_datetime"]
            interpolated = _interpolate_weather(weather_data, eta)
            results[idx] = interpolated

    return results


def _fetch_location_weather(lat, lon, departure_dt):
    """
    Fetch hourly weather for a single location.

    Returns:
        Dict with 'times' (list of datetime) and hourly data (wind, rain, snow).
    """
    cache_key = f"weather:{lat},{lon},{departure_dt.date()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # Request forecast for 2 days starting from departure date
    start_date = departure_dt.date()
    end_date = (departure_dt + timedelta(days=2)).date()

    response = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hourly": "wind_speed_10m,rain,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
        },
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise ValueError(f"Open-Meteo error: {data['error']}")

    hourly = data.get("hourly", {})
    times = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in hourly.get("time", [])]

    result = {
        "times": times,
        "wind_speed_10m": hourly.get("wind_speed_10m", []),
        "rain": hourly.get("rain", []),
        "snowfall": hourly.get("snowfall", []),
    }

    cache.set(cache_key, result, 600)  # 10 minutes
    return result


def _interpolate_weather(weather_data, eta_datetime):
    """
    Interpolate weather data to a specific datetime (ETA).
    Uses nearest hour if ETA falls between hourly data.

    Returns:
        Dict with 'wind_mph', 'rain_in_hr', 'snowfall_in_hr'
    """
    times = weather_data["times"]
    wind_data = weather_data["wind_speed_10m"]
    rain_data = weather_data["rain"]
    snow_data = weather_data["snowfall"]

    if not times:
        return {"wind_mph": 0, "rain_in_hr": 0, "snowfall_in_hr": 0}

    # Find nearest hour to ETA
    nearest_idx = 0
    min_diff = abs((times[0] - eta_datetime).total_seconds())
    for i, t in enumerate(times):
        diff = abs((t - eta_datetime).total_seconds())
        if diff < min_diff:
            min_diff = diff
            nearest_idx = i

    # Clamp to available data
    if nearest_idx >= len(wind_data):
        nearest_idx = len(wind_data) - 1
    if nearest_idx < 0:
        nearest_idx = 0

    return {
        "wind_mph": float(wind_data[nearest_idx]) if nearest_idx < len(wind_data) else 0,
        "rain_in_hr": float(rain_data[nearest_idx]) if nearest_idx < len(rain_data) else 0,
        "snowfall_in_hr": float(snow_data[nearest_idx]) if nearest_idx < len(snow_data) else 0,
    }
