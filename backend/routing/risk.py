"""
Risk level calculation based on weather conditions and truck load.

Risk levels: Low=0, Moderate=1, High=2, Severe=3, No Travel=4
"""

RISK_LOW = 0
RISK_MODERATE = 1
RISK_HIGH = 2
RISK_SEVERE = 3
RISK_NO_TRAVEL = 4

RISK_NAMES = {
    RISK_LOW: "Low",
    RISK_MODERATE: "Moderate",
    RISK_HIGH: "High",
    RISK_SEVERE: "Severe",
    RISK_NO_TRAVEL: "No Travel",
}


def wind_level(wind_mph):
    """Calculate risk level from wind speed (mph).

    <25 Low | 25-34 Moderate | 35-44 High | 45-54 Severe | >=55 No Travel
    """
    if wind_mph < 25:
        return RISK_LOW
    elif wind_mph < 35:
        return RISK_MODERATE
    elif wind_mph < 45:
        return RISK_HIGH
    elif wind_mph < 55:
        return RISK_SEVERE
    else:
        return RISK_NO_TRAVEL


def rain_level(rain_in_hr):
    """Calculate risk level from rain intensity (inches/hour).

    <0.10 Low | 0.10-0.25 Moderate | 0.25-0.50 High | 0.50-1.00 Severe | >1.00 No Travel
    Lower bound inclusive, top threshold strict: 1.00 is Severe, 1.01 is No Travel.
    """
    if rain_in_hr < 0.10:
        return RISK_LOW
    elif rain_in_hr < 0.25:
        return RISK_MODERATE
    elif rain_in_hr < 0.50:
        return RISK_HIGH
    elif rain_in_hr <= 1.00:
        return RISK_SEVERE
    else:
        return RISK_NO_TRAVEL


def snow_level(snow_in_hr):
    """Calculate risk level from snowfall intensity (inches/hour).

    <0.5 Low | 0.5-1.0 Moderate | 1.0-2.0 High | 2.0-3.0 Severe | >3.0 No Travel
    Lower bound inclusive, top threshold strict: 3.0 is Severe, 3.1 is No Travel.
    """
    if snow_in_hr < 0.5:
        return RISK_LOW
    elif snow_in_hr < 1.0:
        return RISK_MODERATE
    elif snow_in_hr < 2.0:
        return RISK_HIGH
    elif snow_in_hr <= 3.0:
        return RISK_SEVERE
    else:
        return RISK_NO_TRAVEL


def checkpoint_level(wind_mph, rain_in_hr, snow_in_hr, load_lbs):
    """
    Calculate checkpoint risk level applying all rules.

    1. Get the worst of wind, rain, snow levels.
    2. Apply load-based adjustments:
       - wind >= 55 mph -> No Travel (any load)
       - wind 45-54 mph AND load > 30,000 lb -> No Travel
       - wind 35-44 mph AND load > 40,000 lb -> Severe (raise to at least Severe)

    Args:
        wind_mph: Wind speed in mph
        rain_in_hr: Rain intensity in inches/hour
        snow_in_hr: Snowfall intensity in inches/hour
        load_lbs: Truck load in pounds

    Returns:
        Risk level (0-4)
    """
    # Get worst of three weather conditions
    weather_level = max(
        wind_level(wind_mph),
        rain_level(rain_in_hr),
        snow_level(snow_in_hr),
    )

    # Apply load-based wind adjustments
    if wind_mph >= 55:
        return RISK_NO_TRAVEL
    elif 45 <= wind_mph < 55 and load_lbs > 30000:
        return RISK_NO_TRAVEL
    elif 35 <= wind_mph < 45 and load_lbs > 40000:
        return max(weather_level, RISK_SEVERE)

    return weather_level
