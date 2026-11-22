"""
Week 7 Step C: SKYGUARD RESCUE mission dashboard - polish.

Adds color-coded risk badges (so LOW/MEDIUM/HIGH/CRITICAL are visually
obvious at a glance, not just text) and surfaces the weather forecast's
own staleness check, so an old cached forecast is never shown as if it
were a live, current reading.

Run with:  streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

# Streamlit only adds this file's own folder to Python's search path, not
# the whole project folder - add the project root explicitly so
# "dashboard.data" and its own imports (app, energy_prediction, etc.) resolve.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from dashboard.data import run_demo_mission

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


st.title("SKYGUARD RESCUE - Mission Dashboard")
st.caption("Advice-only decision support. This software never controls the drone.")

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
