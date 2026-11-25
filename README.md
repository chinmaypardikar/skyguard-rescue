# SKYGUARD RESCUE

Development of an AI-Based Predictive Risk Assessment and Autonomous Recovery
Decision System for Unmanned Aerial Vehicles. Master's engineering project.

The software ADVISES. It never controls motors and never replaces the flight controller.

## Status
Week 7 complete: mission planner, weather/wind, energy, computer vision/perception, AI risk assessment, a recovery decision engine (advice-only: CONTINUE MISSION / REROUTE / RETURN HOME / CONSIDER ALTERNATIVE RECOVERY LOCATION / REQUEST HUMAN INTERVENTION, with a human-readable explanation), and a Streamlit dashboard tying it all together end-to-end with live weather. Simulated data, assumed settings. See CLAUDE.md.

## Setup (macOS, tested)
    python3.12 -m venv .venv
    source .venv/bin/activate

Windows and Linux instructions will be added in Week 8.

## Running the dashboard
    streamlit run dashboard/app.py

Opens a local web page with two tabs: a fixed example demo mission (runs offline, reading the
last saved weather forecast), and "Draw your own area" (draw a real inspection area on the map;
fetches LIVE weather for that exact location).
