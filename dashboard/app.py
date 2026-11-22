"""
Week 7 Step A: SKYGUARD RESCUE mission dashboard - basic layout.

This first version uses PLACEHOLDER numbers only, just to prove the
Streamlit layout works. Step B will replace these placeholders with
real results from your energy, risk, and recovery modules.

Run with:  streamlit run dashboard/app.py
"""

import streamlit as st

st.set_page_config(page_title="SKYGUARD RESCUE Dashboard", layout="wide")

st.title("SKYGUARD RESCUE - Mission Dashboard")
st.caption("Advice-only decision support. This software never controls the drone.")

st.warning("PLACEHOLDER DATA - Step A layout only, not yet wired to real modules.")

# --- Top row: key mission numbers ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Battery remaining (worst case)", "63%")
col2.metric("Planning wind speed", "6.2 m/s")
col3.metric("Energy verdict", "FEASIBLE")
col4.metric("Overall risk", "MEDIUM")

st.divider()

# --- Recovery decision section ---
st.subheader("Recovery recommendation")

decision = "REROUTE"
explanation = (
    "Overall mission risk is MEDIUM; baseline policy recommends REROUTE."
)

if decision in ("CONTINUE_MISSION",):
    st.success(f"Decision: {decision}")
elif decision in ("REROUTE",):
    st.warning(f"Decision: {decision}")
else:
    st.error(f"Decision: {decision}")

st.write(explanation)

st.divider()
st.caption("SIMULATED/PLACEHOLDER data shown above. Real mission data arrives in Step B.")
