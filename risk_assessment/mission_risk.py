"""Combining risk factors into one overall mission risk (Week 5 Step A).

For now this combines only the energy risk factor. Wind margin, perception
(landing-site safety), GPS/navigation quality, communication status and
sensor uncertainty are added as additional named factors in later Week 5
steps - the combine_risk_levels() function underneath already supports any
number of named factors, so adding them later will not require changing
this aggregation logic, only adding more entries to the dictionary.
"""
from risk_assessment.energy_risk import energy_risk_level
from risk_assessment.risk_levels import combine_risk_levels


def assess_mission_risk(energy_result):
    """energy_result: the dict returned by energy_prediction.feasibility.assess_energy()."""
    factor_levels = {
        "energy": energy_risk_level(energy_result),
    }
    return combine_risk_levels(factor_levels)


if __name__ == "__main__":
    # OFFLINE demo: three example energy results (not a real flight), one for
    # each verdict, showing how each maps to a risk level.
    examples = {
        "FEASIBLE":     {"verdict": "FEASIBLE",     "remaining_worst_case_percent": 42.0},
        "MARGINAL":     {"verdict": "MARGINAL",     "remaining_worst_case_percent": 18.0},
        "NOT FEASIBLE": {"verdict": "NOT FEASIBLE", "remaining_worst_case_percent": -5.0},
    }

    print("SIMULATED examples (not a real flight) - energy verdict -> risk level")
    for label, energy_result in examples.items():
        result = assess_mission_risk(energy_result)
        print(f"  verdict {label:<13} -> overall risk {result['overall_risk']:<8} "
              f"(driven by: {', '.join(result['driving_factors'])})")
