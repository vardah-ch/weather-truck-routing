"""
Heatmap grid generation for weather visualization over route corridors.
Generates intensity data for 0-48 hourly forecast points.
"""

import requests
from datetime import datetime, timedelta
from django.core.cache import cache
import math

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def generate_heatmap_data(routes, departure_dt):
    """
    Generate heatmap intensity grid for route corridors (0-48 hours).

    Args:
        routes: List of route dicts with 'geometry' (GeoJSON LineString)
        departure_dt: Departure datetime

    Returns:
        Dict with:
            - hours: List of datetime for each hour (0-48)
            - grids: Dict mapping hour_index to list of intensity points
                    Each point: [lat, lon, intensity (0-1)]
    """
    cache_key = f"heatmap:{','.join(str(hash(str(r['geometry']))) for r in routes)},{departure_dt.date()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # Create grid of sample points along and beside routes
    sample_points = _generate_sample_points(routes)

    if not sample_points:
        return {
            "hours": [],
            "grids": {},
        }

    # Batch fetch weather for all sample points
    weather_by_point = {}
    for lat, lon in set((p["lat"], p["lon"]) for p in sample_points):
        try:
            weather = _fetch_weather_grid(lat, lon, departure_dt)
            weather_by_point[(lat, lon)] = weather
        except Exception as e:
            print(f"Weather fetch failed for {lat},{lon}: {e}")
            weather_by_point[(lat, lon)] = None

    # Build intensity grids for each hour (0-48)
    hours = [(departure_dt + timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
             for h in range(49)]

    grids = {}
    for hour_idx, hour_dt in enumerate(hours):
        grid_points = []
        for point in sample_points:
            lat, lon = point["lat"], point["lon"]
            weather = weather_by_point.get((lat, lon))

            if weather:
                intensity = _get_intensity_for_hour(weather, hour_dt)
            else:
                intensity = 0

            grid_points.append([lat, lon, intensity])

        grids[hour_idx] = grid_points

    result = {
        "hours": [h.isoformat() for h in hours],
        "grids": grids,
    }

    cache.set(cache_key, result, 600)  # 10 minutes
    return result


def _generate_sample_points(routes):
    """
    Generate sample points along and beside routes for heatmap visualization.
    Returns list of dicts with 'lat', 'lon'.
    """
    points = []
    offset_degrees = 0.05  # ~3 miles offset perpendicular

    for route in routes:
        geometry = route.get("geometry", {}).get("coordinates", [])
        if not geometry:
            continue

        # Sample every 5th point along route + offset points
        for i in range(0, len(geometry), 5):
            lon, lat = geometry[i]
            points.append({"lat": lat, "lon": lon})

            # Add offset points (N and S of route)
            if i > 0:
                prev_lon, prev_lat = geometry[i - 1]
                # Perpendicular offset
                dy = lon - prev_lon
                dx = -(lat - prev_lat)
                norm = math.sqrt(dx ** 2 + dy ** 2) + 1e-6
                dx, dy = dx / norm * offset_degrees, dy / norm * offset_degrees

                points.append({"lat": lat + dx, "lon": lon + dy})
                points.append({"lat": lat - dx, "lon": lon - dy})

    return points


def _fetch_weather_grid(lat, lon, departure_dt):
    """Fetch weather hourly data for a grid point."""
    cache_key = f"weather_grid:{lat},{lon},{departure_dt.date()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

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
        return None

    hourly = data.get("hourly", {})
    times = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in hourly.get("time", [])]

    result = {
        "times": times,
        "wind": hourly.get("wind_speed_10m", []),
        "rain": hourly.get("rain", []),
        "snowfall": hourly.get("snowfall", []),
    }

    cache.set(cache_key, result, 600)
    return result


def _get_intensity_for_hour(weather, hour_dt):
    """
    Calculate intensity (0-1) for a grid point at a given hour.
    Intensity based on worst weather condition (wind, rain, snowfall).
    """
    times = weather.get("times", [])
    if not times:
        return 0

    # Find nearest hour
    nearest_idx = 0
    min_diff = abs((times[0] - hour_dt).total_seconds())
    for i, t in enumerate(times):
        diff = abs((t - hour_dt).total_seconds())
        if diff < min_diff:
            min_diff = diff
            nearest_idx = i

    if nearest_idx >= len(times):
        nearest_idx = len(times) - 1

    wind = float(weather["wind"][nearest_idx]) if nearest_idx < len(weather["wind"]) else 0
    rain = float(weather["rain"][nearest_idx]) if nearest_idx < len(weather["rain"]) else 0
    snow = float(weather["snowfall"][nearest_idx]) if nearest_idx < len(weather["snowfall"]) else 0

    # Normalize to 0-1
    # Wind: scale by 55 mph (No Travel threshold)
    wind_intensity = min(wind / 55, 1.0)
    # Rain: scale by 1.0 in/hr (No Travel threshold)
    rain_intensity = min(rain / 1.0, 1.0)
    # Snow: scale by 3.0 in/hr (No Travel threshold)
    snow_intensity = min(snow / 3.0, 1.0)

    # Overall intensity: worst of the three
    intensity = max(wind_intensity, rain_intensity, snow_intensity)

    return round(intensity, 2)
