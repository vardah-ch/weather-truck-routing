import json
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .geocode import geocode
from .routes import get_routes
from .checkpoint import generate_checkpoints
from .weather import get_weather_for_checkpoints
from .risk import checkpoint_level, RISK_NAMES
from .recommend import recommend_route
from .heatmap import generate_heatmap_data


@csrf_exempt
@require_http_methods(["POST"])
def plan(request):
    """
    POST /api/plan

    Request body:
    {
        "origin": "Dallas, TX",
        "destination": "Denver, CO",
        "departure": "2026-12-15T08:00:00Z",  (ISO 8601 UTC)
        "load_lbs": 25000
    }

    Response:
    {
        "routes": [
            {
                "id": "A",
                "distance_miles": 800,
                "duration_seconds": 43200,
                "geometry": {...},
                "checkpoints": [
                    {
                        "lat": 32.5, "lon": -97.5,
                        "distance_from_start": 25,
                        "distance_to_next": 25,
                        "eta": "2026-12-15T10:30:00Z",
                        "wind_mph": 15,
                        "rain_in_hr": 0.05,
                        "snowfall_in_hr": 0,
                        "level": "Low"
                    },
                    ...
                ],
                "summary": {
                    "no_travel_miles": 0,
                    "severe_miles": 50,
                    "high_miles": 150,
                    "avg_weighted_risk": 1.5
                }
            },
            ...
        ],
        "recommended_id": "A",
        "recommendation": "Route A: 50 Severe miles vs 120 on Route B",
        "ranking": [...]
    }
    """
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    origin = body.get("origin", "").strip()
    destination = body.get("destination", "").strip()
    departure_str = body.get("departure", "").strip()
    load_lbs = body.get("load_lbs", 20000)

    if not origin or not destination or not departure_str:
        return JsonResponse({
            "error": "Required fields: origin, destination, departure"
        }, status=400)

    try:
        load_lbs = int(load_lbs)
    except (ValueError, TypeError):
        return JsonResponse({"error": "load_lbs must be an integer"}, status=400)

    try:
        departure_dt = datetime.fromisoformat(departure_str.replace("Z", "+00:00"))
    except ValueError:
        return JsonResponse({
            "error": "departure must be ISO 8601 format (e.g., 2026-12-15T08:00:00Z)"
        }, status=400)

    try:
        # Geocode origin and destination
        origin_lat, origin_lon, origin_name = geocode(origin)
        dest_lat, dest_lon, dest_name = geocode(destination)

        # Get 3 route options
        route_options = get_routes(origin_lat, origin_lon, dest_lat, dest_lon)

        # Generate checkpoints and fetch weather for each route
        routes_with_weather = []
        for route in route_options:
            # Generate checkpoints along the route
            checkpoints = generate_checkpoints(
                route["geometry"]["coordinates"],
                route["distance_miles"],
                route["duration_seconds"],
                departure_dt,
            )

            # Fetch weather for each checkpoint
            checkpoint_weather = get_weather_for_checkpoints(checkpoints, departure_dt)

            # Calculate risk levels and augment checkpoints
            enriched_checkpoints = []
            for cp, weather in zip(checkpoints, checkpoint_weather):
                level = checkpoint_level(
                    weather["wind_mph"],
                    weather["rain_in_hr"],
                    weather["snowfall_in_hr"],
                    load_lbs,
                )

                enriched_checkpoints.append({
                    "lat": cp["lat"],
                    "lon": cp["lon"],
                    "distance_from_start": cp["distance_from_start"],
                    "distance_to_next": cp["distance_to_next"],
                    "eta": cp["eta_datetime"].isoformat(),
                    "wind_mph": round(weather["wind_mph"], 2),
                    "rain_in_hr": round(weather["rain_in_hr"], 2),
                    "snowfall_in_hr": round(weather["snowfall_in_hr"], 2),
                    "level": RISK_NAMES[level],
                })

            routes_with_weather.append({
                "id": route["id"],
                "distance_miles": route["distance_miles"],
                "duration_seconds": route["duration_seconds"],
                "geometry": route["geometry"],
                "checkpoints": enriched_checkpoints,
            })

        # Recommend best route
        recommendation_input = []
        for route in routes_with_weather:
            route_input = {
                "id": route["id"],
                "distance_miles": route["distance_miles"],
                "duration_seconds": route["duration_seconds"],
                "checkpoints": [
                    {
                        "level": {"Low": 0, "Moderate": 1, "High": 2, "Severe": 3, "No Travel": 4}[cp["level"]],
                        "distance_from_start": cp["distance_from_start"],
                        "distance_to_next": cp["distance_to_next"],
                    }
                    for cp in route["checkpoints"]
                ]
            }
            recommendation_input.append(route_input)

        recommendation = recommend_route(recommendation_input)

        # Build response
        response_routes = []
        for route in routes_with_weather:
            stats = recommendation["routes_stats"].get(route["id"], {})
            response_routes.append({
                "id": route["id"],
                "distance_miles": route["distance_miles"],
                "duration_seconds": route["duration_seconds"],
                "duration_hours": round(route["duration_seconds"] / 3600, 1),
                "geometry": route["geometry"],
                "checkpoints": route["checkpoints"],
                "summary": {
                    "no_travel_miles": stats.get("no_travel_miles", 0),
                    "severe_miles": stats.get("severe_miles", 0),
                    "high_miles": stats.get("high_miles", 0),
                    "avg_weighted_risk": stats.get("avg_weighted_risk", 0),
                }
            })

        return JsonResponse({
            "origin": {"name": origin_name, "lat": origin_lat, "lon": origin_lon},
            "destination": {"name": dest_name, "lat": dest_lat, "lon": dest_lon},
            "departure": departure_dt.isoformat(),
            "load_lbs": load_lbs,
            "routes": response_routes,
            "recommended_id": recommendation["recommended_id"],
            "recommendation": recommendation["reason"],
            "ranking": recommendation["ranking"],
        })

    except ValueError as e:
        return JsonResponse({"error": str(e)}, status=400)
    except Exception as e:
        print(f"Routing error: {e}")
        return JsonResponse({"error": f"Routing failed: {str(e)}"}, status=500)


@csrf_exempt
@require_http_methods(["POST", "GET"])
def heatmap(request):
    """
    GET/POST /api/heatmap

    Query params or body:
    {
        "routes": [{"geometry": {...}}, ...],  (from /api/plan response)
        "departure": "2026-12-15T08:00:00Z"
    }

    Response:
    {
        "hours": ["2026-12-15T08:00:00+00:00", ...],
        "grids": {
            "0": [[lat, lon, intensity], ...],
            "1": [...],
            ...
        }
    }
    """
    try:
        if request.method == "GET":
            routes_str = request.GET.get("routes", "[]")
            departure_str = request.GET.get("departure", "")
        else:
            body = json.loads(request.body)
            routes_str = json.dumps(body.get("routes", []))
            departure_str = body.get("departure", "")

        routes = json.loads(routes_str)

        if not departure_str:
            return JsonResponse({"error": "departure required"}, status=400)

        try:
            departure_dt = datetime.fromisoformat(departure_str.replace("Z", "+00:00"))
        except ValueError:
            return JsonResponse({"error": "Invalid departure format"}, status=400)

        heatmap_data = generate_heatmap_data(routes, departure_dt)

        return JsonResponse(heatmap_data)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        print(f"Heatmap error: {e}")
        return JsonResponse({"error": f"Heatmap failed: {str(e)}"}, status=500)
