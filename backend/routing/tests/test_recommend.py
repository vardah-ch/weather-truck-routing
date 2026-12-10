"""
Tests for recommend.py route recommendation logic.
"""

import pytest
from routing.recommend import recommend_route, calculate_route_stats
from routing.risk import RISK_LOW, RISK_MODERATE, RISK_HIGH, RISK_SEVERE, RISK_NO_TRAVEL


class TestCalculateRouteStats:
    """Tests for route statistics calculation."""

    def test_single_checkpoint_all_low(self):
        """Single checkpoint, all low risk."""
        checkpoints = [
            {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 100}
        ]
        stats = calculate_route_stats(checkpoints, 100)

        assert stats["no_travel_miles"] == 0
        assert stats["severe_miles"] == 0
        assert stats["high_miles"] == 0
        assert stats["avg_weighted_risk"] == RISK_LOW

    def test_single_checkpoint_severe(self):
        """Single checkpoint, severe risk."""
        checkpoints = [
            {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 50}
        ]
        stats = calculate_route_stats(checkpoints, 50)

        assert stats["severe_miles"] == 50
        assert stats["avg_weighted_risk"] == RISK_SEVERE

    def test_two_checkpoints_different_levels(self):
        """Two checkpoints with different risk levels."""
        checkpoints = [
            {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 50},
            {"level": RISK_HIGH, "distance_from_start": 50, "distance_to_next": 0}
        ]
        stats = calculate_route_stats(checkpoints, 100)

        assert stats["high_miles"] > 0
        assert stats["avg_weighted_risk"] > RISK_LOW

    def test_accumulated_risk_levels(self):
        """Route with mix of risk levels accumulates correctly."""
        checkpoints = [
            {"level": RISK_NO_TRAVEL, "distance_from_start": 0, "distance_to_next": 20},
            {"level": RISK_SEVERE, "distance_from_start": 20, "distance_to_next": 30},
            {"level": RISK_HIGH, "distance_from_start": 50, "distance_to_next": 20},
            {"level": RISK_LOW, "distance_from_start": 70, "distance_to_next": 0}
        ]
        stats = calculate_route_stats(checkpoints, 100)

        assert stats["no_travel_miles"] > 0
        assert stats["severe_miles"] > 0
        assert stats["high_miles"] > 0


class TestRecommendRoute:
    """Tests for route recommendation logic."""

    def test_fewer_severe_miles_wins(self):
        """Fewer Severe miles beats a faster route."""
        routes = [
            {
                "id": "A",
                "distance_miles": 100,
                "duration_seconds": 3600,  # 1 hour
                "checkpoints": [
                    {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 50},
                    {"level": RISK_SEVERE, "distance_from_start": 50, "distance_to_next": 0}
                ]
            },
            {
                "id": "B",
                "distance_miles": 100,
                "duration_seconds": 3000,  # Faster by 10 minutes
                "checkpoints": [
                    {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 20},
                    {"level": RISK_LOW, "distance_from_start": 20, "distance_to_next": 0}
                ]
            }
        ]

        result = recommend_route(routes)
        # Route B has fewer Severe miles (20 vs 100), so it should win despite Route A being slightly slower
        assert result["recommended_id"] == "B"

    def test_tie_on_severe_then_high_miles_decides(self):
        """When Severe miles tie, fewer High miles wins."""
        routes = [
            {
                "id": "X",
                "distance_miles": 100,
                "duration_seconds": 3600,
                "checkpoints": [
                    {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 30},
                    {"level": RISK_HIGH, "distance_from_start": 30, "distance_to_next": 50},
                    {"level": RISK_LOW, "distance_from_start": 80, "distance_to_next": 0}
                ]
            },
            {
                "id": "Y",
                "distance_miles": 100,
                "duration_seconds": 3700,
                "checkpoints": [
                    {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 30},
                    {"level": RISK_HIGH, "distance_from_start": 30, "distance_to_next": 20},
                    {"level": RISK_LOW, "distance_from_start": 50, "distance_to_next": 0}
                ]
            }
        ]

        result = recommend_route(routes)
        # Both have 30 Severe miles, but Y has fewer High miles (20 vs 50)
        assert result["recommended_id"] == "Y"

    def test_tie_on_all_risk_then_time_wins(self):
        """When all risk metrics tie, shorter time wins."""
        routes = [
            {
                "id": "SLOW",
                "distance_miles": 100,
                "duration_seconds": 4000,
                "checkpoints": [
                    {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 100}
                ]
            },
            {
                "id": "FAST",
                "distance_miles": 100,
                "duration_seconds": 3000,
                "checkpoints": [
                    {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 100}
                ]
            }
        ]

        result = recommend_route(routes)
        assert result["recommended_id"] == "FAST"

    def test_all_no_travel_returns_least_bad_with_warning(self):
        """If all routes have No Travel miles, return least bad with warning."""
        routes = [
            {
                "id": "WORSE",
                "distance_miles": 50,
                "duration_seconds": 3000,
                "checkpoints": [
                    {"level": RISK_NO_TRAVEL, "distance_from_start": 0, "distance_to_next": 50}
                ]
            },
            {
                "id": "BETTER",
                "distance_miles": 50,
                "duration_seconds": 3100,
                "checkpoints": [
                    {"level": RISK_SEVERE, "distance_from_start": 0, "distance_to_next": 25},
                    {"level": RISK_NO_TRAVEL, "distance_from_start": 25, "distance_to_next": 0}
                ]
            }
        ]

        result = recommend_route(routes)
        # BETTER has fewer No Travel miles (25 vs 50)
        assert result["recommended_id"] == "BETTER"
        assert "No Travel" in result["reason"]

    def test_recommendation_reason_format(self):
        """Reason should be clear plain-English comparison."""
        routes = [
            {
                "id": "RECOMMENDED",
                "distance_miles": 100,
                "duration_seconds": 3600,
                "checkpoints": [
                    {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 100}
                ]
            },
            {
                "id": "ALTERNATIVE",
                "distance_miles": 100,
                "duration_seconds": 3900,
                "checkpoints": [
                    {"level": RISK_MODERATE, "distance_from_start": 0, "distance_to_next": 100}
                ]
            }
        ]

        result = recommend_route(routes)
        assert "RECOMMENDED" in result["reason"]
        reason_lower = result["reason"].lower()
        assert "risk" in reason_lower or "time" in reason_lower or "severe" in reason_lower

    def test_empty_routes_list(self):
        """Empty routes list returns None."""
        result = recommend_route([])
        assert result["recommended_id"] is None

    def test_ranking_order(self):
        """Ranking should be sorted best to worst."""
        routes = [
            {
                "id": "THIRD",
                "distance_miles": 100,
                "duration_seconds": 5000,
                "checkpoints": [
                    {"level": RISK_NO_TRAVEL, "distance_from_start": 0, "distance_to_next": 100}
                ]
            },
            {
                "id": "FIRST",
                "distance_miles": 100,
                "duration_seconds": 3600,
                "checkpoints": [
                    {"level": RISK_LOW, "distance_from_start": 0, "distance_to_next": 100}
                ]
            },
            {
                "id": "SECOND",
                "distance_miles": 100,
                "duration_seconds": 3900,
                "checkpoints": [
                    {"level": RISK_MODERATE, "distance_from_start": 0, "distance_to_next": 100}
                ]
            }
        ]

        result = recommend_route(routes)
        assert result["ranking"][0]["id"] == "FIRST"
        assert result["ranking"][1]["id"] == "SECOND"
        assert result["ranking"][2]["id"] == "THIRD"
