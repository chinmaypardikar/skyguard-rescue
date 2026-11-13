"""Turning the Week 3 energy feasibility verdict into a risk level
(Week 5 Step A).

This deliberately only reads the verdict string, not the raw numbers -
all the actual energy physics, wind-feasibility checking and ASSUMED model
error margin already live in energy_prediction/feasibility.py. This module's
only job is to translate that verdict into the common risk-level language
the rest of Week 5 and Week 6 will use.
"""

_VERDICT_TO_RISK = {
    "FEASIBLE": "LOW",
    "MARGINAL": "MEDIUM",
    "NOT FEASIBLE": "CRITICAL",
}


def energy_risk_level(energy_result):
    """energy_result: the dict returned by energy_prediction.feasibility.assess_energy()."""
    verdict = energy_result["verdict"]
    if verdict not in _VERDICT_TO_RISK:
        raise ValueError(f"Unknown energy verdict: {verdict!r}. Expected one of {list(_VERDICT_TO_RISK)}")
    return _VERDICT_TO_RISK[verdict]
