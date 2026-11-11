"""Day 2: a decision function that reads a dictionary and explains its choice.

LEARNING EXAMPLE with SIMULATED numbers. Not real flight logic.
"""

from app.day2_functions import decide_fixed_threshold

RESERVE_PERCENT = 10   # safety cushion: never plan to land with less than this
REQUIRED_KEYS = ["battery_percent", "return_energy_percent", "gps_quality"]


def decide_with_status(status):
    """Return a dictionary with a 'decision' and a 'reason'."""
    # Input validation: every required value must be present.
    missing = []
    for key in REQUIRED_KEYS:
        if key not in status:
            missing.append(key)
    if missing:
        raise ValueError(f"Missing required values: {missing}")

    # Spare energy = what is left in the battery after flying home.
    margin = status["battery_percent"] - status["return_energy_percent"]

    # Rule 1 (mandatory safety rule, checked first): enough energy to get home?
    if margin < RESERVE_PERCENT:
        return {
            "decision": "RETURN HOME",
            "reason": f"Only {margin}% battery would remain after returning home, "
                      f"which is below the {RESERVE_PERCENT}% reserve.",
        }

    # Rule 2: navigation quality.
    if status["gps_quality"] == "poor":
        return {
            "decision": "REQUEST HUMAN INTERVENTION",
            "reason": "GPS quality is poor, so a human pilot should take over.",
        }

    # Rule 3: nothing is wrong.
    return {
        "decision": "CONTINUE MISSION",
        "reason": f"Spare energy is {margin}% and GPS quality is {status['gps_quality']}.",
    }


if __name__ == "__main__":
    # A dictionary of dictionaries: each scenario has a name and its own status.
    scenarios = {
        "Low spare energy": {
            "battery_percent": 45, "return_energy_percent": 40, "gps_quality": "good",
        },
        "Healthy flight": {
            "battery_percent": 70, "return_energy_percent": 20, "gps_quality": "good",
        },
        "Poor GPS": {
            "battery_percent": 80, "return_energy_percent": 20, "gps_quality": "poor",
        },
    }

    print("All values below are SIMULATED examples.\n")
    for name, status in scenarios.items():
        fixed = decide_fixed_threshold(status["battery_percent"])
        result = decide_with_status(status)
        print(f"Scenario: {name}")
        print(f"  Fixed rule : {fixed}")
        print(f"  Status rule: {result['decision']}")
        print(f"  Reason     : {result['reason']}\n")
