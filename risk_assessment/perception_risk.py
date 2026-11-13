"""Turning the Week 4 descent-monitor decision into a risk level (Week 5 Step C).

Unlike energy and wind, perception risk is only KNOWN once a landing is
actually being attempted (you need camera frames from the descent to run
Step D's monitor). So this factor is optional in assess_mission_risk():
during pre-flight planning there is no perception_result yet, and the
overall risk is based on energy and wind alone. Once a landing is under
way, the perception factor is added in and can raise the risk further -
it can never lower a risk that energy or wind already set.
"""

_DECISION_TO_RISK = {
    "CONTINUE_DESCENT": "LOW",
    "HOLD_AND_REASSESS": "MEDIUM",
    "ABORT_LANDING": "CRITICAL",
}


def perception_risk_level(descent_result):
    """descent_result: the dict returned by perception.landing_monitor.assess_descent()."""
    decision = descent_result["decision"]
    if decision not in _DECISION_TO_RISK:
        raise ValueError(f"Unknown descent decision: {decision!r}. Expected one of {list(_DECISION_TO_RISK)}")
    return _DECISION_TO_RISK[decision]
