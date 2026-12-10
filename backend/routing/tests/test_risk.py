"""
Tests for risk.py calculation rules.
"""

import pytest
from routing.risk import (
    wind_level, rain_level, snow_level, checkpoint_level,
    RISK_LOW, RISK_MODERATE, RISK_HIGH, RISK_SEVERE, RISK_NO_TRAVEL
)


class TestWindLevel:
    def test_wind_low(self):
        assert wind_level(0) == RISK_LOW
        assert wind_level(24.9) == RISK_LOW

    def test_wind_moderate(self):
        assert wind_level(25) == RISK_MODERATE
        assert wind_level(30) == RISK_MODERATE
        assert wind_level(34.9) == RISK_MODERATE

    def test_wind_high(self):
        assert wind_level(35) == RISK_HIGH
        assert wind_level(44.9) == RISK_HIGH

    def test_wind_severe(self):
        assert wind_level(45) == RISK_SEVERE
        assert wind_level(54.9) == RISK_SEVERE

    def test_wind_no_travel(self):
        assert wind_level(55) == RISK_NO_TRAVEL
        assert wind_level(100) == RISK_NO_TRAVEL


class TestRainLevel:
    def test_rain_low(self):
        assert rain_level(0) == RISK_LOW
        assert rain_level(0.09) == RISK_LOW

    def test_rain_moderate(self):
        assert rain_level(0.10) == RISK_MODERATE
        assert rain_level(0.15) == RISK_MODERATE
        assert rain_level(0.249) == RISK_MODERATE

    def test_rain_high(self):
        assert rain_level(0.25) == RISK_HIGH  # Lower bound inclusive
        assert rain_level(0.40) == RISK_HIGH
        assert rain_level(0.499) == RISK_HIGH

    def test_rain_severe(self):
        assert rain_level(0.50) == RISK_SEVERE
        assert rain_level(0.75) == RISK_SEVERE
        assert rain_level(1.00) == RISK_SEVERE  # Top threshold inclusive

    def test_rain_no_travel(self):
        assert rain_level(1.01) == RISK_NO_TRAVEL  # Top threshold strict
        assert rain_level(2.0) == RISK_NO_TRAVEL


class TestSnowLevel:
    def test_snow_low(self):
        assert snow_level(0) == RISK_LOW
        assert snow_level(0.49) == RISK_LOW

    def test_snow_moderate(self):
        assert snow_level(0.5) == RISK_MODERATE
        assert snow_level(0.75) == RISK_MODERATE
        assert snow_level(0.999) == RISK_MODERATE

    def test_snow_high(self):
        assert snow_level(1.0) == RISK_HIGH
        assert snow_level(1.5) == RISK_HIGH
        assert snow_level(1.999) == RISK_HIGH

    def test_snow_severe(self):
        assert snow_level(2.0) == RISK_SEVERE
        assert snow_level(2.5) == RISK_SEVERE
        assert snow_level(3.0) == RISK_SEVERE  # Top threshold inclusive

    def test_snow_no_travel(self):
        assert snow_level(3.1) == RISK_NO_TRAVEL  # Top threshold strict
        assert snow_level(5.0) == RISK_NO_TRAVEL


class TestCheckpointLevel:
    """Tests for load-adjusted checkpoint levels."""

    def test_wind_44_mph_41000_lb(self):
        """wind 44 mph + 41,000 lb -> Severe"""
        level = checkpoint_level(44, 0, 0, 41000)
        assert level == RISK_SEVERE

    def test_wind_45_mph_31000_lb(self):
        """wind 45 mph + 31,000 lb -> No Travel"""
        level = checkpoint_level(45, 0, 0, 31000)
        assert level == RISK_NO_TRAVEL

    def test_wind_45_mph_30000_lb(self):
        """wind 45 mph + 30,000 lb -> Severe (not No Travel because load = 30000)"""
        level = checkpoint_level(45, 0, 0, 30000)
        assert level == RISK_SEVERE

    def test_wind_55_mph_1000_lb(self):
        """wind 55 mph + 1,000 lb -> No Travel"""
        level = checkpoint_level(55, 0, 0, 1000)
        assert level == RISK_NO_TRAVEL

    def test_rain_0_25(self):
        """rain 0.25 -> High"""
        level = checkpoint_level(0, 0.25, 0, 10000)
        assert level == RISK_HIGH

    def test_rain_1_00(self):
        """rain 1.00 -> Severe"""
        level = checkpoint_level(0, 1.00, 0, 10000)
        assert level == RISK_SEVERE

    def test_rain_1_01(self):
        """rain 1.01 -> No Travel"""
        level = checkpoint_level(0, 1.01, 0, 10000)
        assert level == RISK_NO_TRAVEL

    def test_snow_3_0(self):
        """snow 3.0 -> Severe"""
        level = checkpoint_level(0, 0, 3.0, 10000)
        assert level == RISK_SEVERE

    def test_snow_3_1(self):
        """snow 3.1 -> No Travel"""
        level = checkpoint_level(0, 0, 3.1, 10000)
        assert level == RISK_NO_TRAVEL

    def test_mixed_conditions_worst(self):
        """Mixed conditions take the worst level."""
        # wind=20 (Low), rain=0.75 (Severe), snow=0.1 (Low) -> Severe
        level = checkpoint_level(20, 0.75, 0.1, 10000)
        assert level == RISK_SEVERE

    def test_mixed_with_load_adjustment(self):
        """Mixed: wind 35-44 + load > 40,000 raises to Severe."""
        # wind=40 (High), rain=0.15 (Moderate), snow=0 (Low), load=41000
        # Base level: max(High, Moderate, Low) = High
        # Load adjustment: wind 35-44 AND load > 40,000 -> raise to Severe
        level = checkpoint_level(40, 0.15, 0, 41000)
        assert level == RISK_SEVERE

    def test_no_weather_no_load_effect(self):
        """Clear conditions regardless of load."""
        level = checkpoint_level(10, 0.05, 0.1, 50000)
        assert level == RISK_LOW
