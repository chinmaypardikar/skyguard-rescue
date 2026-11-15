"""
Week 6 Step A: baseline recovery decision.

This is the FIRST, simplest layer of the recovery decision engine.
It only looks at the overall mission risk level (produced by
risk_assessment.mission_risk.assess_mission_risk()) and maps it to a
baseline recommendation. It does NOT yet check things like whether
returning home is actually energy-feasible, or whether an alternative
safe landing site exists - those checks are added in later steps.

This module gives ADVICE ONLY. It never issues flight-control commands
and must never override the flight controller or the human pilot.
"""

RISK_TO_DECISION = {
    "LOW": "CONTINUE_MISSION",
    "MEDIUM": "REROUTE",
    "HIGH": "RETURN_HOME",
    "CRITICAL": "REQUEST_HUMAN_INTERVENTION",
}


def basic_recovery_decision(mission_risk_result):
    """
    Map an overall mission risk level to a baseline recovery decision.

    mission_risk_result: the dict returned by
        risk_assessment.mission_risk.assess_mission_risk(), which must
        contain "overall_risk" (one of LOW/MEDIUM/HIGH/CRITICAL) and
        "driving_factors" (list of factor names causing that risk).

    Returns a dict:
        {
            "decision": one of CONTINUE_MISSION / REROUTE / RETURN_HOME /
                        REQUEST_HUMAN_INTERVENTION,
            "overall_risk": the risk level this was based on,
            "driving_factors": passed through unchanged, for explainability,
            "reason": a short human-readable explanation string,
        }

    Raises ValueError if overall_risk is missing or not a recognised level.
    """
    overall = mission_risk_result.get("overall_risk")
    if overall not in RISK_TO_DECISION:
        raise ValueError(
            f"Unknown or missing overall_risk: {overall!r}. "
            f"Expected one of {list(RISK_TO_DECISION.keys())}."
        )

    decision = RISK_TO_DECISION[overall]
    driving_factors = mission_risk_result.get("driving_factors", [])

    return {
        "decision": decision,
        "overall_risk": overall,
        "driving_factors": driving_factors,
        "reason": (
            f"Overall mission risk is {overall}; baseline policy "
            f"recommends {decision}."
        ),
    }


if __name__ == "__main__":
    demo_cases = [
        {"overall_risk": "LOW", "driving_factors": []},
        {"overall_risk": "MEDIUM", "driving_factors": ["wind"]},
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"overall_risk": "CRITICAL", "driving_factors": ["perception", "energy"]},
    ]
    for case in demo_cases:
        result = basic_recovery_decision(case)
        print(
            f"risk={result['overall_risk']:<9} -> decision={result['decision']:<28} "
            f"driving_factors={result['driving_factors']}"
        )
