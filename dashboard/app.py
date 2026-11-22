"""
Week 7 Step B: SKYGUARD RESCUE mission dashboard - wired to real modules.

Runs one example pre-flight mission (SIMULATED example land, offline
saved weather forecast) through the real energy / risk / recovery
chain, via dashboard.data.run_demo_mission(), and displays the results.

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

    # --- Top row: key mission numbers ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Battery remaining (worst case)", f"{result['remaining_worst_case_percent']:.0f}%")
    col2.metric("Planning wind speed", f"{result['wind_speed_ms']:.1f} m/s")
    col3.metric("Energy verdict", result["energy_verdict"])
    col4.metric("Overall risk", result["overall_risk"])

    st.divider()

    # --- Risk breakdown ---
    st.subheader("Risk breakdown")
    risk_col1, risk_col2 = st.columns(2)
    risk_col1.write(f"Energy risk: **{result['energy_risk_level']}**")
    risk_col2.write(f"Wind risk: **{result['wind_risk_level']}**")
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
