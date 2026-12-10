"""
Route recommendation logic using lexicographic ordering.

Recommendation tuple per route:
(No Travel miles, Severe miles, High miles, average risk mile-weighted, travel time seconds)

Fewest first at every step (lexicographic).
"""

from .risk import (
    RISK_LOW, RISK_MODERATE, RISK_HIGH, RISK_SEVERE, RISK_NO_TRAVEL,
    RISK_NAMES
)


def calculate_route_stats(checkpoints, total_distance_miles):
    """
    Calculate accumulated risk miles and average weighted risk for a route.

    Each checkpoint has: level, distance_from_start, distance_to_next.
    Each checkpoint represents the miles around it: (distance_to_prev/2 + distance_to_next/2).

    Args:
        checkpoints: List of dicts with keys: 'level', 'distance_from_start', 'distance_to_next'
        total_distance_miles: Total route distance in miles

    Returns:
        Dict with:
            - no_travel_miles: Cumulative No Travel miles
            - severe_miles: Cumulative Severe miles (not counting No Travel)
            - high_miles: Cumulative High miles (not counting Severe or higher)
            - avg_weighted_risk: Mile-weighted average risk level
            - total_risk_weighted: Sum of (level * miles) for all checkpoints
    """
    no_travel_miles = 0.0
    severe_miles = 0.0
    high_miles = 0.0
    total_risk_weighted = 0.0

    for i, checkpoint in enumerate(checkpoints):
        level = checkpoint["level"]
        distance_to_next = checkpoint.get("distance_to_next", 0)

        # For each checkpoint, compute miles around it
        # Exception: last checkpoint contributes only distance_from_start for the remaining segment
        if i == len(checkpoints) - 1:
            # Last checkpoint: remaining miles to destination
            if i > 0:
                miles_for_checkpoint = (checkpoints[i - 1].get("distance_to_next", 0) / 2 +
                                       (total_distance_miles - checkpoint["distance_from_start"]))
            else:
                miles_for_checkpoint = total_distance_miles
        else:
            # Non-last checkpoints
            prev_distance_to_next = checkpoints[i - 1].get("distance_to_next", 0) if i > 0 else 0
            miles_for_checkpoint = (prev_distance_to_next / 2 + distance_to_next / 2)

        # Accumulate by risk level
        if level == RISK_NO_TRAVEL:
            no_travel_miles += miles_for_checkpoint
        elif level == RISK_SEVERE:
            severe_miles += miles_for_checkpoint
        elif level == RISK_HIGH:
            high_miles += miles_for_checkpoint

        total_risk_weighted += level * miles_for_checkpoint

    avg_weighted_risk = total_risk_weighted / total_distance_miles if total_distance_miles > 0 else 0

    return {
        "no_travel_miles": round(no_travel_miles, 2),
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "avg_weighted_risk": round(avg_weighted_risk, 2),
        "total_risk_weighted": total_risk_weighted,
    }


def recommend_route(routes):
    """
    Recommend the best route using lexicographic ordering.

    Each route must have:
        - id (or index)
        - duration_seconds
        - distance_miles
        - checkpoints: list of dicts with 'level', 'distance_from_start', 'distance_to_next'

    Returns:
        Dict with:
            - recommended_id: ID of recommended route
            - reason: Plain-English explanation
            - ranking: List of route stats tuples, sorted best to worst
            - routes_stats: Dict mapping route id to stats dict
    """
    if not routes:
        return {
            "recommended_id": None,
            "reason": "No routes provided.",
            "ranking": [],
            "routes_stats": {},
        }

    # Calculate stats for each route
    route_stats_dict = {}
    ranking = []

    for route in routes:
        route_id = route.get("id", route.get("index", len(route_stats_dict)))
        stats = calculate_route_stats(route["checkpoints"], route["distance_miles"])
        route_stats_dict[route_id] = stats

        # Lexicographic tuple: (no_travel, severe, high, avg_risk, time_seconds)
        sort_tuple = (
            stats["no_travel_miles"],
            stats["severe_miles"],
            stats["high_miles"],
            stats["avg_weighted_risk"],
            route["duration_seconds"],
        )

        ranking.append({
            "id": route_id,
            "sort_tuple": sort_tuple,
            "stats": stats,
            "duration_seconds": route["duration_seconds"],
            "distance_miles": route["distance_miles"],
        })

    # Sort by lexicographic tuple
    ranking.sort(key=lambda x: x["sort_tuple"])

    # Build reason
    best = ranking[0]
    best_id = best["id"]
    best_stats = best["stats"]

    # Check if any route has No Travel miles
    any_no_travel = any(r["stats"]["no_travel_miles"] > 0 for r in ranking)

    if best_stats["no_travel_miles"] > 0:
        # Best has No Travel; warn but still recommend
        reason = (
            f"Route {best_id}: {best_stats['no_travel_miles']} No Travel miles (all routes have No Travel risk). "
            f"Recommend only as last resort."
        )
    else:
        # Build comparison reason
        reason = f"Route {best_id}: "

        # Compare on the first differing criterion
        if best_stats["no_travel_miles"] == 0:
            if best_stats["severe_miles"] != ranking[1]["stats"]["severe_miles"]:
                reason += (
                    f"{best_stats['severe_miles']} Severe miles vs "
                    f"{ranking[1]['stats']['severe_miles']} on Route {ranking[1]['id']}"
                )
            elif best_stats["high_miles"] != ranking[1]["stats"]["high_miles"]:
                reason += (
                    f"{best_stats['high_miles']} High miles vs "
                    f"{ranking[1]['stats']['high_miles']} on Route {ranking[1]['id']}"
                )
            elif best_stats["avg_weighted_risk"] != ranking[1]["stats"]["avg_weighted_risk"]:
                reason += (
                    f"Better average risk ({best_stats['avg_weighted_risk']}) vs "
                    f"{ranking[1]['stats']['avg_weighted_risk']} on Route {ranking[1]['id']}"
                )
            else:
                reason += (
                    f"Shorter time ({best['duration_seconds']}s vs "
                    f"{ranking[1]['duration_seconds']}s on Route {ranking[1]['id']})"
                )

    return {
        "recommended_id": best_id,
        "reason": reason,
        "ranking": [
            {
                "id": r["id"],
                "no_travel_miles": r["stats"]["no_travel_miles"],
                "severe_miles": r["stats"]["severe_miles"],
                "high_miles": r["stats"]["high_miles"],
                "avg_weighted_risk": r["stats"]["avg_weighted_risk"],
                "duration_seconds": r["duration_seconds"],
                "distance_miles": r["distance_miles"],
            }
            for r in ranking
        ],
        "routes_stats": route_stats_dict,
    }
