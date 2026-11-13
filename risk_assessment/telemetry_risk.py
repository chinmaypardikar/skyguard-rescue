"""SIMULATED telemetry risk factors: GPS/navigation quality, communication
link quality, sensor uncertainty (Week 5 Step D).

IMPORTANT: there is no real drone flying yet, so there is no real GPS fix,
radio link, or sensor data to read. Each of these three factors is a
SIMULATED quality score from 0 (unusable) to 100 (perfect), standing in for
real telemetry until the drone exists and hardware integration begins.
These numbers must never be presented as real measurements, and must be
replaced with actual telemetry readings once the hardware exists.
"""


def quality_risk_level(quality_percent, risk_settings):
    """quality_percent: a SIMULATED 0-100 score (higher = better).
    risk_settings: must contain telemetry_critical_below, telemetry_high_below,
    telemetry_medium_below (percentages, with
    0 <= telemetry_critical_below < telemetry_high_below < telemetry_medium_below <= 100)."""
    critical_below = risk_settings["telemetry_critical_below"]
    high_below = risk_settings["telemetry_high_below"]
    medium_below = risk_settings["telemetry_medium_below"]
    if not 0 <= critical_below < high_below < medium_below <= 100:
        raise ValueError(
            "telemetry thresholds must satisfy "
            "0 <= telemetry_critical_below < telemetry_high_below < telemetry_medium_below <= 100"
        )
    if not 0 <= quality_percent <= 100:
        raise ValueError(f"quality_percent must be between 0 and 100, got {quality_percent}")

    if quality_percent < critical_below:
        return "CRITICAL"
    elif quality_percent < high_below:
        return "HIGH"
    elif quality_percent < medium_below:
        return "MEDIUM"
    else:
        return "LOW"
