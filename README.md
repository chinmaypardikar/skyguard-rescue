# SKYGUARD RESCUE

**An AI-based predictive risk assessment and autonomous recovery decision system for unmanned aerial vehicles (UAVs), built for search-and-rescue missions.**

Master's engineering project — Mechatronics, Hochschule Nordhausen.

![SKYGUARD RESCUE dashboard](documentation/dashboard_screenshot.png)

---

## What it does

SKYGUARD RESCUE is a ground-based decision-support tool for UAV search-and-rescue operations. It does **not** fly the drone — it never sends commands to the flight controller and never overrides the pilot. Instead, it gives the operator clear, data-backed answers to the questions that actually matter before and during a mission:

- Can this drone realistically complete this mission on its current battery?
- How will wind and weather affect that?
- If something changes mid-flight, what's the safest next move?

The operator always makes the final call. The software's only job is to make that call an informed one.

## How it works

The system is built from six modules that feed into one dashboard:

1. **Mission Planning** — the operator draws the inspection area and marks a launch point on a map. The system automatically generates a full lawnmower-pattern survey route, spaced to match the camera's coverage footprint.

2. **Weather & Wind** — pulls a live forecast (via the Open-Meteo API) for the exact mission location and time, then builds a conservative "planning wind" estimate that assumes the forecast could be wrong, rather than trusting it blindly.

3. **Energy Prediction** — estimates battery usage for every phase of the flight (take-off, transit, survey, return, landing) using real aerodynamics: momentum theory for hovering, and a drag-based model for forward flight that accounts for wind. Produces a clear FEASIBLE / MARGINAL / NOT FEASIBLE verdict before take-off.

4. **Risk Assessment** — combines the energy verdict with wind conditions and temperature into one overall risk rating (LOW / MODERATE / HIGH), so the operator isn't left mentally juggling three separate numbers under time pressure.

5. **Person Detection** — before recommending a landing or recovery site, a pre-trained HOG + SVM machine-learning model (OpenCV) scans the candidate site for people. If anyone is detected, that site is automatically ruled unsafe, regardless of how clear the terrain otherwise looks.

6. **Recovery Decision Engine** — if conditions change mid-mission, this proposes the safest options (return to launch, divert to an alternate landing point, etc.), each with its own energy cost — as recommendations only, never as automatic actions.

All of this comes together in a **Streamlit dashboard** that runs locally, showing the mission plan, live weather, energy feasibility, and risk rating in one place, and exports a ready-to-fly `.plan` file for QGroundControl.

## Current status

**Works now (350 automated tests passing):**
- Mission planning, weather/wind integration, and physics-based energy prediction
- Rule-based risk assessment combining energy, wind, and temperature into one overall rating
- Person-detection perception module (trained OpenCV HOG+SVM model) screening candidate landing sites for people
- Recovery decision engine (advice-only: CONTINUE MISSION / REROUTE / RETURN HOME / CONSIDER ALTERNATIVE RECOVERY LOCATION / REQUEST HUMAN INTERVENTION, each with a human-readable explanation)
- Full Streamlit dashboard tying all of the above together with live weather

**Runs on simulated data:**
- All vehicle and battery parameters are currently simulated placeholders, pending calibration against a real, physically instrumented drone
- The perception module has been validated against synthetic test scenes and sample photos, not live onboard camera footage

**Planned:**
- Building and flying the physical drone
- Replacing synthetic perception test images with real camera frames
- Calibrating the energy model against real flight telemetry

## Tech stack

Python, Streamlit, NumPy, Open-Meteo API, PX4/MAVLink (for mission export), pytest.

## Setup (macOS, tested)

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows and Linux instructions coming soon.

## Running the dashboard

```
streamlit run dashboard/app.py
```

Opens a local web page with two tabs: a fixed example demo mission (runs offline, reading the last saved weather forecast), and "Draw your own area" (draw a real inspection area on the map; fetches LIVE weather for that exact location).

## Safety

This software is advisory only. It does not control the aircraft, does not override the pilot, and does not bypass any flight-controller safety threshold. The human operator always makes the final decision.