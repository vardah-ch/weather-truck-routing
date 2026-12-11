"""
Checkpoint generation along routes.

Checkpoint spacing rule (config constant):
- Route <= 100 mi: every 10 mi
- Route <= 500 mi: every 25 mi
- Route > 500 mi: every 50 mi

ETA at checkpoint = departure + route_duration * (distance_along_route / total_distance)
"""

from datetime import datetime, timedelta
import math


CHECKPOINT_SPACING = {
    100: 10,
    500: 25,
    float('inf'): 50,
}


def get_checkpoint_spacing(route_distance_miles):
    """
    Determine checkpoint spacing (miles) based on total route distance.
    """
    for threshold, spacing in sorted(CHECKPOINT_SPACING.items()):
        if route_distance_miles <= threshold:
            return spacing
    return 50


def generate_checkpoints(geometry, total_distance_miles, total_duration_seconds, departure_dt):
    """
    Generate checkpoints along a route at regular intervals.

    Args:
        geometry: GeoJSON LineString from OSRM (list of [lon, lat] pairs)
        total_distance_miles: Total route distance
        total_duration_seconds: Total travel time
        departure_dt: Departure datetime (naive UTC assumed)

    Returns:
        List of dicts with keys:
            - lat, lon: Checkpoint location
            - distance_from_start: Distance along route (miles)
            - distance_to_next: Distance to next checkpoint (miles)
            - eta_datetime: Estimated arrival time
    """
    if not geometry or len(geometry) < 2:
        return []

    spacing = get_checkpoint_spacing(total_distance_miles)

    # Accumulate distance along the route
    coords = geometry  # List of [lon, lat]
    cumulative_distance = 0
    segment_distances = []

    for i in range(len(coords) - 1):
        lon1, lat1 = coords[i]
        lon2, lat2 = coords[i + 1]
        segment_miles = _haversine_distance(lat1, lon1, lat2, lon2)
        segment_distances.append(segment_miles)
        cumulative_distance += segment_miles

    # Generate checkpoint locations at spacing intervals
    checkpoints = []
    checkpoint_distance = spacing
    coord_idx = 0
    dist_along_segment = 0

    while checkpoint_distance < total_distance_miles:
        # Find the segment containing this checkpoint distance
        accumulated = 0
        for seg_idx, seg_distance in enumerate(segment_distances):
            if accumulated + seg_distance >= checkpoint_distance:
                # Checkpoint is in this segment
                remaining = checkpoint_distance - accumulated
                fraction = remaining / seg_distance

                lon1, lat1 = coords[seg_idx]
                lon2, lat2 = coords[seg_idx + 1]

                # Linear interpolation
                lat = lat1 + (lat2 - lat1) * fraction
                lon = lon1 + (lon2 - lon1) * fraction

                # ETA: departure + (checkpoint_distance / total_distance) * total_duration
                fraction_of_route = checkpoint_distance / total_distance_miles
                eta_seconds = total_duration_seconds * fraction_of_route
                eta_datetime = departure_dt + timedelta(seconds=eta_seconds)

                checkpoints.append({
                    "lat": lat,
                    "lon": lon,
                    "distance_from_start": round(checkpoint_distance, 2),
                    "distance_to_next": spacing,
                    "eta_datetime": eta_datetime,
                })

                break

            accumulated += seg_distance

        checkpoint_distance += spacing

    # Add final checkpoint at destination
    lat_dest, lon_dest = coords[-1][1], coords[-1][0]
    final_distance = round(total_distance_miles, 2)

    if not checkpoints or abs(checkpoints[-1]["distance_from_start"] - final_distance) > 1:
        checkpoints.append({
            "lat": lat_dest,
            "lon": lon_dest,
            "distance_from_start": final_distance,
            "distance_to_next": 0,
            "eta_datetime": departure_dt + timedelta(seconds=total_duration_seconds),
        })

    # Set distance_to_next for all but last
    for i in range(len(checkpoints) - 1):
        if i < len(checkpoints) - 1:
            next_distance = checkpoints[i + 1]["distance_from_start"]
            checkpoints[i]["distance_to_next"] = round(next_distance - checkpoints[i]["distance_from_start"], 2)

    return checkpoints


def _haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two lat/lon points in miles.
    """
    R = 3959  # Earth radius in miles

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c
