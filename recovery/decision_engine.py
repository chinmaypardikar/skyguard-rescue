"""
Week 6 Step A/B: recovery decision engine.

Step A (basic_recovery_decision): the simplest possible mapping from
overall mission risk to a baseline recommendation.

Step B (recovery_decision): takes the Step A baseline and checks it
against the energy feasibility verdict (from
energy_prediction.feasibility.assess_energy()) before confirming a
RETURN_HOME recommendation. There is no live, mid-flight "distance from
current position to home" check yet - that needs real telemetry, which
is still SIMULATED for this project. This step works with whatever
energy feasibility assessment is available (currently a pre-flight
assessment of the whole mission, including the return leg).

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


def recovery_decision(mission_risk_result, energy_result):
    """
    Step B: start from the Step A baseline decision, then sanity-check a
    RETURN_HOME recommendation against the energy feasibility verdict.

    energy_result: the dict returned by
        energy_prediction.feasibility.assess_energy(), which contains a
        "verdict" field: "FEASIBLE" / "MARGINAL" / "NOT FEASIBLE".

    If the baseline decision is RETURN_HOME but the energy verdict is
    "NOT FEASIBLE", returning home may not be achievable, so the decision
    is escalated to CONSIDER_ALTERNATIVE_RECOVERY_LOCATION instead of
    blindly trusting the risk-level mapping. If the verdict is "MARGINAL",
    RETURN_HOME is kept, but a note flags the thin energy margin.

    Returns a dict:
        {
            "decision": the (possibly escalated) decision,
            "overall_risk": passed through from the baseline,
            "driving_factors": passed through from the baseline,
            "energy_verdict": the verdict this check was based on,
            "reason": the baseline's reason string,
            "notes": list of extra explanation strings added by this check,
        }
    """
    baseline = basic_recovery_decision(mission_risk_result)
    decision = baseline["decision"]
    notes = []

    if decision == "RETURN_HOME":
        verdict = energy_result.get("verdict")
        if verdict == "NOT FEASIBLE":
            decision = "CONSIDER_ALTERNATIVE_RECOVERY_LOCATION"
            notes.append(
                "Baseline recommended RETURN_HOME, but the energy "
                "assessment verdict is NOT FEASIBLE, so returning home may "
                "not be achievable. Recommending an alternative recovery "
                "location instead."
            )
        elif verdict == "MARGINAL":
            notes.append(
                "RETURN_HOME confirmed, but the energy assessment verdict "
                "is MARGINAL - the reserve margin is thin."
            )

    return {
        "decision": decision,
        "overall_risk": baseline["overall_risk"],
        "driving_factors": baseline["driving_factors"],
        "energy_verdict": energy_result.get("verdict"),
        "reason": baseline["reason"],
        "notes": notes,
    }


if __name__ == "__main__":
    demo_cases = [
        ("HIGH risk, FEASIBLE energy", {"overall_risk": "HIGH", "driving_factors": ["energy"]}, {"verdict": "FEASIBLE"}),
        ("HIGH risk, MARGINAL energy", {"overall_risk": "HIGH", "driving_factors": ["wind"]}, {"verdict": "MARGINAL"}),
        ("HIGH risk, NOT FEASIBLE energy", {"overall_risk": "HIGH", "driving_factors": ["energy", "wind"]}, {"verdict": "NOT FEASIBLE"}),
        ("LOW risk, FEASIBLE energy", {"overall_risk": "LOW", "driving_factors": []}, {"verdict": "FEASIBLE"}),
    ]
    for label, mission_risk_result, energy_result in demo_cases:
        result = recovery_decision(mission_risk_result, energy_result)
        print(f"{label:<32} -> decision={result['decision']:<32} notes={result['notes']}")
