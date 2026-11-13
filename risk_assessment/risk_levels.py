"""Combining several individual risk factors into one overall risk level
(Week 5 Step A).

MANDATORY SAFETY RULE: the overall risk is always the SINGLE WORST factor,
never an average. The project's mandatory-safety rule says a favourable
average must never override a serious individual problem - this function
is exactly that rule, expressed as code.
"""

RISK_LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
_SEVERITY = {level: index for index, level in enumerate(RISK_LEVELS)}


def combine_risk_levels(factor_levels):
    """factor_levels: a dict mapping a factor name (e.g. "energy", "wind") to
    one of RISK_LEVELS. Returns {"overall_risk", "driving_factors",
    "factor_levels"}. driving_factors lists every factor tied for the worst
    level, not just one, so nothing is hidden when two different problems
    are equally serious."""
    if not factor_levels:
        raise ValueError("factor_levels must not be empty")

    for name, level in factor_levels.items():
        if level not in _SEVERITY:
            raise ValueError(f"Unknown risk level for '{name}': {level!r}. Must be one of {RISK_LEVELS}")

    worst_severity = max(_SEVERITY[level] for level in factor_levels.values())
    worst_level = RISK_LEVELS[worst_severity]
    driving_factors = [name for name, level in factor_levels.items() if _SEVERITY[level] == worst_severity]

    return {
        "overall_risk": worst_level,
        "driving_factors": driving_factors,
        "factor_levels": dict(factor_levels),
    }
