"""
Example: how landing_site.assess_landing_zone() plugs into the existing
recovery decision engine.

This is a worked example, written to match the style of your existing
recovery/risk modules (assess_energy, overall risk rating, etc.) - copy
the pattern into your real recovery_decision engine, adjusting names to
match your actual function signatures.
"""

from perception.landing_site import assess_landing_zone


def recovery_recommendation(energy_verdict: str, risk_rating: str, candidate_landing_image) -> dict:
    """
    Combine the existing energy/risk signals with the new perception
    signal to produce one recovery recommendation.

    energy_verdict : "FEASIBLE" | "MARGINAL" | "NOT FEASIBLE"   (from feasibility.py)
    risk_rating    : "LOW" | "MODERATE" | "HIGH"                (from your risk assessment module)
    candidate_landing_image : path or frame for the proposed landing zone
    """
    perception = assess_landing_zone(candidate_landing_image)

    # The perception signal can veto an otherwise-fine landing zone,
    # exactly the way a NOT FEASIBLE energy verdict already forces a
    # HIGH overall risk rating in your existing precedence logic.
    if not perception.safe:
        return {
            "recommendation": "CONSIDER ALTERNATIVE RECOVERY LOCATION",
            "reason": perception.verdict,
            "source": "perception (AI landing-site safety check)",
            "detections": perception.detections,
        }

    if energy_verdict == "NOT FEASIBLE" or risk_rating == "HIGH":
        return {
            "recommendation": "RETURN HOME",
            "reason": f"energy={energy_verdict}, risk={risk_rating}",
            "source": "energy + risk modules",
        }

    if energy_verdict == "MARGINAL" or risk_rating == "MODERATE":
        return {
            "recommendation": "REQUEST HUMAN INTERVENTION",
            "reason": f"energy={energy_verdict}, risk={risk_rating}, landing zone clear",
            "source": "energy + risk modules",
        }

    return {
        "recommendation": "CONTINUE MISSION",
        "reason": "energy and risk nominal, landing zone clear",
        "source": "all modules",
    }


if __name__ == "__main__":
    import cv2
    from skimage import data

    person_photo = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    print(recovery_recommendation("FEASIBLE", "LOW", person_photo))
