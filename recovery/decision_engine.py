"""
Week 6 Step A/B/C/D: recovery decision engine.

Step A (basic_recovery_decision): the simplest possible mapping from
overall mission risk to a baseline recommendation.

Step B: checks a RETURN_HOME recommendation against the energy
feasibility verdict (energy_prediction.feasibility.assess_energy()).
If energy is NOT FEASIBLE, escalates to
CONSIDER_ALTERNATIVE_RECOVERY_LOCATION.

Step C: checks a CONSIDER_ALTERNATIVE_RECOVERY_LOCATION recommendation
against actual landing-candidate safety data
(perception.hazard_check.assess_candidate_safety() results). If no
candidate is CLEAR - or that data simply isn't available - it is not
safe to confidently recommend an alternative location, so the decision
escalates further to REQUEST_HUMAN_INTERVENTION.

Step D: adds a single "explanation" field to the result - the baseline
reason plus any escalation notes, joined into one human-readable
sentence - so a pilot or dashboard can display why the decision was
made without having to piece "reason" and "notes" together themselves.
REROUTE and CONTINUE_MISSION decisions pass through unchanged, since
there is no further data (yet) to sanity-check them against.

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


def has_safe_alternative_location(candidate_safety_results):
    """
    True if at least one landing candidate's safety assessment has
    status "CLEAR".

    candidate_safety_results: a list of dicts, each as returned by
        perception.hazard_check.assess_candidate_safety() (each has a
        "status" field: CLEAR / HAZARD_NEARBY / HAZARD_OVERLAP).
    """
    return any(c.get("status") == "CLEAR" for c in candidate_safety_results)


def recovery_decision(mission_risk_result, energy_result, candidate_safety_results=None):
    """
    Step A + B + C combined: baseline decision, then energy-feasibility
    check on RETURN_HOME, then landing-candidate-safety check on
    CONSIDER_ALTERNATIVE_RECOVERY_LOCATION.

    candidate_safety_results: optional list of dicts from
        perception.hazard_check.assess_candidate_safety(), one per
        landing candidate. Pass None if this data has not been
        gathered (e.g. no camera frame checked yet) - this is treated
        as "cannot confirm a safe alternative", not as "there is one".

    Returns a dict:
        {
            "decision": the (possibly escalated) decision,
            "overall_risk": passed through from the baseline,
            "driving_factors": passed through from the baseline,
            "energy_verdict": the verdict Step B was based on,
            "reason": the baseline's reason string,
            "notes": list of extra explanation strings added by Step B/C,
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

    if decision == "CONSIDER_ALTERNATIVE_RECOVERY_LOCATION":
        if candidate_safety_results is None:
            decision = "REQUEST_HUMAN_INTERVENTION"
            notes.append(
                "No landing-candidate safety data was provided, so a safe "
                "alternative recovery location cannot be confirmed. "
                "Escalating to REQUEST_HUMAN_INTERVENTION."
            )
        elif not has_safe_alternative_location(candidate_safety_results):
            decision = "REQUEST_HUMAN_INTERVENTION"
            notes.append(
                "No CLEAR landing candidate was found among the checked "
                "locations, so a safe alternative recovery location cannot "
                "be confirmed. Escalating to REQUEST_HUMAN_INTERVENTION."
            )
        else:
            notes.append(
                "At least one CLEAR landing candidate is available as an "
                "alternative recovery location."
            )

    explanation = " ".join([baseline["reason"]] + notes)

    return {
        "decision": decision,
        "overall_risk": baseline["overall_risk"],
        "driving_factors": baseline["driving_factors"],
        "energy_verdict": energy_result.get("verdict"),
        "reason": baseline["reason"],
        "notes": notes,
        "explanation": explanation,
    }


if __name__ == "__main__":
    demo_cases = [
        (
            "HIGH risk, NOT FEASIBLE energy, one CLEAR candidate",
            {"overall_risk": "HIGH", "driving_factors": ["energy"]},
            {"verdict": "NOT FEASIBLE"},
            [{"status": "HAZARD_NEARBY"}, {"status": "CLEAR"}],
        ),
        (
            "HIGH risk, NOT FEASIBLE energy, no CLEAR candidate",
            {"overall_risk": "HIGH", "driving_factors": ["energy"]},
            {"verdict": "NOT FEASIBLE"},
            [{"status": "HAZARD_NEARBY"}, {"status": "HAZARD_OVERLAP"}],
        ),
        (
            "HIGH risk, NOT FEASIBLE energy, no candidate data at all",
            {"overall_risk": "HIGH", "driving_factors": ["energy"]},
            {"verdict": "NOT FEASIBLE"},
            None,
        ),
        (
            "HIGH risk, FEASIBLE energy (candidate data irrelevant)",
            {"overall_risk": "HIGH", "driving_factors": ["energy"]},
            {"verdict": "FEASIBLE"},
            None,
        ),
    ]
    for label, mission_risk_result, energy_result, candidates in demo_cases:
        result = recovery_decision(mission_risk_result, energy_result, candidates)
        print(f"{label}\n  -> decision={result['decision']}\n  explanation={result['explanation']}\n")
