"""
Routing integration with OSRM (Open Source Routing Machine).
Uses public instance at router.project-osrm.org.
"""

import requests
from django.core.cache import cache

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"


def get_routes(origin_lat, origin_lon, dest_lat, dest_lon):
    """
    Get up to 3 alternative routes from origin to destination.

    Args:
        origin_lat, origin_lon: Starting point
        dest_lat, dest_lon: Ending point

    Returns:
        List of dicts with keys:
            - id: "A", "B", "C"
            - distance_miles: Total distance
            - duration_seconds: Total travel time
            - geometry: GeoJSON LineString of route
    """
    cache_key = f"routes:{origin_lat},{origin_lon},{dest_lat},{dest_lon}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # Build coordinate string: lon,lat;lon,lat
    coords = f"{origin_lon},{origin_lat};{dest_lon},{dest_lat}"

    # Request 3 alternatives with full geometry
    response = requests.get(
        f"{OSRM_URL}/{coords}",
        params={
            "alternatives": "true",
            "overview": "full",
            "geometries": "geojson",
        },
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok":
        raise ValueError(f"OSRM error: {data.get('code')}")

    routes = []
    for idx, route in enumerate(data.get("routes", [])):
        route_id = chr(65 + idx)  # "A", "B", "C"

        # Convert meters to miles (1 meter = 0.000621371 miles)
        distance_miles = route["distance"] * 0.000621371

        routes.append({
            "id": route_id,
            "distance_miles": round(distance_miles, 2),
            "duration_seconds": int(route["duration"]),
            "geometry": route["geometry"],
        })

    # If fewer than 3, create extras via offset waypoints
    if len(routes) < 3:
        routes.extend(_create_offset_routes(
            origin_lat, origin_lon, dest_lat, dest_lon,
            len(routes)
        ))

    # Deduplicate by geometry hash
    seen_hashes = set()
    deduped = []
    for route in routes:
        geom_str = str(route["geometry"]["coordinates"][:5])  # First 5 points
        geom_hash = hash(geom_str)
        if geom_hash not in seen_hashes:
            seen_hashes.add(geom_hash)
            deduped.append(route)

    result = deduped[:3]
    cache.set(cache_key, result, 600)  # 10 minutes

    return result


def _create_offset_routes(origin_lat, origin_lon, dest_lat, dest_lon, existing_count):
    """
    Create additional routes via offset waypoints to reach 3 total.
    Offset by ~0.1 degrees (~6-7 miles).
    """
    offset = 0.1
    extra_routes = []

    if existing_count < 1:
        # Route via north offset
        waypoint_lat = (origin_lat + dest_lat) / 2 + offset
        waypoint_lon = (origin_lon + dest_lon) / 2
        try:
            route = _route_via_waypoint(
                origin_lat, origin_lon, waypoint_lat, waypoint_lon, dest_lat, dest_lon
            )
            if route:
                route["id"] = chr(65 + existing_count)
                extra_routes.append(route)
        except Exception:
            pass

    if existing_count + len(extra_routes) < 2:
        # Route via south offset
        waypoint_lat = (origin_lat + dest_lat) / 2 - offset
        waypoint_lon = (origin_lon + dest_lon) / 2
        try:
            route = _route_via_waypoint(
                origin_lat, origin_lon, waypoint_lat, waypoint_lon, dest_lat, dest_lon
            )
            if route:
                route["id"] = chr(65 + existing_count + len(extra_routes))
                extra_routes.append(route)
        except Exception:
            pass

    return extra_routes


def _route_via_waypoint(lat1, lon1, lat_wp, lon_wp, lat2, lon2):
    """Route from (lat1, lon1) via (lat_wp, lon_wp) to (lat2, lon2)."""
    coords = f"{lon1},{lat1};{lon_wp},{lat_wp};{lon2},{lat2}"
    response = requests.get(
        f"{OSRM_URL}/{coords}",
        params={
            "overview": "full",
            "geometries": "geojson",
        },
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        return None

    route = data["routes"][0]
    distance_miles = route["distance"] * 0.000621371

    return {
        "distance_miles": round(distance_miles, 2),
        "duration_seconds": int(route["duration"]),
        "geometry": route["geometry"],
    }
