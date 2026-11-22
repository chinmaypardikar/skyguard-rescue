"""
Week 7 Step D: SKYGUARD RESCUE mission dashboard - route map.

Adds a 2D route map (home point, inspection area boundary, flight path)
drawn from the real mission plan, using matplotlib. This map uses LOCAL
coordinates in metres (origin = home point), not a real-world satellite
map - a real-world map is a future extension once a real flying site is
chosen (see CLAUDE.md open decisions).

Run with:  streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

# Streamlit only adds this file's own folder to Python's search path, not
# the whole project folder - add the project root explicitly so
# "dashboard.data" and its own imports (app, energy_prediction, etc.) resolve.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import streamlit as st

from dashboard.data import build_route_points, get_demo_plan, run_demo_mission

st.set_page_config(page_title="SKYGUARD RESCUE Dashboard", layout="wide")


def render_risk_badge(label, level):
    """Show a risk level as a colored box: green/yellow/red by severity."""
    text = f"{label}: **{level}**"
    if level == "LOW":
        st.success(text)
    elif level == "MEDIUM":
        st.warning(text)
    elif level in ("HIGH", "CRITICAL"):
        st.error(text)
    else:
        st.write(text)


def render_route_map(plan):
    """Draw the mission's inspection-area boundary, flight path, and
    waypoints (colored by type) as a 2D local-coordinate map."""
    route = build_route_points(plan)

    fig, ax = plt.subplots(figsize=(6, 6))

    land_x = [p[0] for p in route["land_boundary"]]
    land_y = [p[1] for p in route["land_boundary"]]
    ax.plot(land_x, land_y, color="tab:blue", linewidth=1.5, label="Inspection area boundary")

    for leg in route["legs"]:
        ax.plot([leg["x1"], leg["x2"]], [leg["y1"], leg["y2"]], color="tab:orange", linewidth=1)

    type_colors = {"HOME": "tab:green", "RETURN": "tab:red"}
    for wp_type in sorted({wp["type"] for wp in route["waypoints"]}):
        points = [wp for wp in route["waypoints"] if wp["type"] == wp_type]
        ax.scatter(
            [wp["x"] for wp in points], [wp["y"] for wp in points],
            color=type_colors.get(wp_type, "tab:gray"), label=wp_type, s=40, zorder=3,
        )

    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title("Mission route (local coordinates - SIMULATED example)")
    ax.legend(loc="best", fontsize=8)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)

    st.pyplot(fig)


st.title("SKYGUARD RESCUE - Mission Dashboard")
st.caption("Advice-only decision support. This software never controls the drone.")

st.subheader("Mission map")
st.caption(
    "Local coordinates in metres (origin = home point). Not a real-world satellite "
    "map yet - that needs a real flying site, see CLAUDE.md open decisions."
)
render_route_map(get_demo_plan())

st.divider()

result = run_demo_mission()

if "error" in result:
    st.error(result["error"])
    st.info(
        "If this is a weather error, try running `python -m weather.service` "
        "once to refresh the saved forecast, then reload this page."
    )
else:
    st.caption(
        f"SIMULATED example mission. Weather: {result['forecast_source']}, "
        f"{result['forecast_age_hours']:.1f} h old. Planned take-off: {result['take_off_time']}."
    )

    if not result["forecast_usable"] or result["forecast_warnings"]:
        warning_lines = result["forecast_warnings"] or [
            f"Forecast is {result['forecast_age_hours']:.1f} hours old and may not be "
            "current enough for a live flight decision."
        ]
        st.warning(
            "STALE/FLAGGED WEATHER DATA - the numbers below use an old or flagged "
            "forecast, not a live reading:\n\n"
            + "\n".join(f"- {line}" for line in warning_lines)
        )

    # --- Top row: key mission numbers ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Battery remaining (worst case)", f"{result['remaining_worst_case_percent']:.0f}%")
    col2.metric("Planning wind speed", f"{result['wind_speed_ms']:.1f} m/s")
    col3.metric("Energy verdict", result["energy_verdict"])
    col4.metric("Overall risk", result["overall_risk"])

    st.divider()

    # --- Risk breakdown, color-coded ---
    st.subheader("Risk breakdown")
    risk_col1, risk_col2, risk_col3 = st.columns(3)
    with risk_col1:
        render_risk_badge("Energy risk", result["energy_risk_level"])
    with risk_col2:
        render_risk_badge("Wind risk", result["wind_risk_level"])
    with risk_col3:
        render_risk_badge("Overall risk", result["overall_risk"])
    if result["driving_factors"]:
        st.write(f"Driving factor(s): **{', '.join(result['driving_factors'])}**")

    st.divider()

    # --- Recovery decision section ---
    st.subheader("Recovery recommendation")

    decision = result["decision"]
    if decision == "CONTINUE_MISSION":
        st.success(f"Decision: {decision}")
    elif decision in ("REROUTE", "RETURN_HOME"):
        st.warning(f"Decision: {decision}")
    else:
        st.error(f"Decision: {decision}")

    st.write(result["explanation"])

    with st.expander("Energy assessment reasons"):
        for reason in result["energy_reasons"]:
            st.write(f"- {reason}")

st.divider()
st.caption("Real module output above (SIMULATED example mission land and offline weather forecast).")
