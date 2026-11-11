"""Day 2: the fixed-threshold battery rule as a reusable function.

LEARNING EXAMPLE. This becomes the 'fixed battery-threshold return-to-home'
baseline that we compare against our smarter decision engine in Week 6.
"""

RETURN_HOME_THRESHOLD = 30   # percent: at or below this, return home
WARNING_THRESHOLD = 50       # percent: at or below this, watch the battery


def decide_fixed_threshold(battery_percent):
    """Return a decision text based only on the battery percentage."""
    # Input validation: refuse values that cannot be a real battery level.
    if battery_percent < 0 or battery_percent > 100:
        raise ValueError(f"Battery must be between 0 and 100, got {battery_percent}")

    if battery_percent > WARNING_THRESHOLD:
        return "CONTINUE MISSION"
    elif battery_percent > RETURN_HOME_THRESHOLD:
        return "CONTINUE MISSION, BUT WATCH THE BATTERY"
    else:
        return "RETURN HOME"


if __name__ == "__main__":
    # Try several battery levels in one go.
    for level in [100, 80, 50, 40, 30, 20, 0]:
        print(f"Battery {level:>3}% -> {decide_fixed_threshold(level)}")
