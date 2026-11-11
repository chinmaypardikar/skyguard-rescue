"""Day 3: simple statistics on a list of wind speeds.

LEARNING EXAMPLE with SIMULATED numbers. In Week 2 the list will come from Open-Meteo.
"""

# ASSUMPTION for learning only: wind speed (m/s) above which we call it "too windy".
# The real limit will come from the drone's tested capability.
WIND_LIMIT_MS = 8.0


def summarise_wind(readings, wind_limit=WIND_LIMIT_MS):
    """Return average, maximum, minimum and the number of readings above the limit."""
    # Input validation: refuse data that cannot be right.
    if len(readings) == 0:
        raise ValueError("The list of wind readings is empty")
    for speed in readings:
        if speed < 0:
            raise ValueError(f"Wind speed cannot be negative, got {speed}")

    # Count how many readings are above the limit, using a loop.
    above_limit = 0
    for speed in readings:
        if speed > wind_limit:
            above_limit = above_limit + 1

    return {
        "count": len(readings),
        "average": sum(readings) / len(readings),
        "maximum": max(readings),
        "minimum": min(readings),
        "above_limit": above_limit,
    }


if __name__ == "__main__":
    # SIMULATED hourly wind speeds in metres per second.
    simulated_wind = [3.2, 4.1, 5.0, 6.8, 7.5, 9.1, 8.4, 5.9]

    result = summarise_wind(simulated_wind)

    print(f"SIMULATED hourly wind speeds (m/s): {simulated_wind}")
    print(f"Average : {result['average']:.2f} m/s")
    print(f"Maximum : {result['maximum']} m/s")
    print(f"Minimum : {result['minimum']} m/s")
    print(f"Hours above {WIND_LIMIT_MS} m/s limit: {result['above_limit']} of {result['count']}")
