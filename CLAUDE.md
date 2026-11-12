# CLAUDE.md - SKYGUARD RESCUE project memory

## Project
Master's project: AI-based predictive risk assessment and recovery decision support for a
self-built quadcopter. The software ADVISES. It never controls motors and never replaces the
flight controller. The pilot's radio override and the flight controller's failsafes always stay.

Product idea: the operator draws an inspection area (any land shape) and a safe landing point,
reads a pre-flight feasibility report (energy, wind, success %), presses take-off, and the drone
flies the inspection and returns to the safe landing point.

Decisions the engine will make: CONTINUE MISSION, REROUTE, RETURN HOME,
CONSIDER ALTERNATIVE RECOVERY LOCATION, REQUEST HUMAN INTERVENTION.

## Rules
- Mandatory safety rules override any favourable score or average.
- Never connect to or arm a real drone without explicit permission.
- Label simulated data SIMULATED, assumptions ASSUMED, forecasts as forecasts. Never present
  simulated results as real measurements.
- Validate inputs, handle failures with clear messages, write tests, use pathlib,
  keep settings in config/settings.json (no hard-coded limits in code).
- User is a beginner: explain in simple English, one step at a time, wait for confirmation.
- Explain any command that modifies or deletes files before running it.

## Setup (macOS, Apple Silicon)
- Python 3.12.12 from Homebrew. Do NOT use the Anaconda base Python (3.14).
- Every new Terminal:
    cd ~/Projects/SKYGUARD_RESCUE
    source .venv/bin/activate
- Run tests: python -m pytest
- Run a module: python -m package.module   (for example python -m mission_planning.planner)

## Conventions
- Local coordinates in metres: origin (0, 0) = home / safe landing point, x = east, y = north.
- Heading = direction the drone flies TO (compass degrees, 0 = north, 90 = east).
- Wind direction = direction the wind comes FROM.
- Headwind > 0 = wind against the drone, < 0 = tailwind.
- Times from the forecast are local time of the site. Download times are UTC.

## Module map
- app/            config loader, Day 2-3 learning code (decision toys, wind statistics, JSON helpers)
- mission_planning/  area, polygon (area, point-in-polygon), survey (camera spacing),
                  waypoints (lawnmower route), planner (plan_mission)
- weather/        open_meteo (download and parse), wind (height, headwind/crosswind),
                  flight_window (forecast hours, planning wind with margin), service (live/saved/age)
- config/settings.json  all ASSUMED limits and mission settings
- data/           saved forecast and sample route/plan (SIMULATED example land)
- tests/          automated tests (no internet needed)

## Known limitations
- Survey lines run east-west only. Concave (for example U-shaped) land is refused.
- Survey lines end exactly on the boundary (no safety margin yet).
- Route starts at the lowest survey line, not the one nearest home.
- Wind at flight height is a straight-line blend of 10 m and 80 m values.
- Gusts are forecast only at 10 m, so they probably underestimate gusts at flight height.
- One wind value for the whole area; direction is taken from the strongest hour.
- Forecast-error margin, wind limit, camera field of view, cruise speed are ASSUMED.
- The location in config is an example, not the real flying site.

## Progress
- Week 1 (done): environment, project structure, Git, Python basics, config file, mission planner.
- Week 2 (done): Open-Meteo download, wind at flight height, headwind/crosswind per leg,
  flight window and planning wind with margin, live/saved forecast with age check. 104 tests.
- Week 3 (next): battery and energy prediction (physics baseline with assumed drone values).
- Later: perception (OpenCV), risk assessment, recovery decision engine, Monte Carlo comparison
  (fixed threshold vs energy-only vs multi-factor), Streamlit dashboard, documentation.
- Week 3 Step A complete: battery energy (Wh), usable energy with ASSUMED health factor, reserve, energy from V x I x t and from flight logs (trapezoid rule), battery settings in config, 119 tests passing.
- Week 3 Step B complete: hover power from momentum theory with ASSUMED drone values and efficiency, air density from temperature, calibration from a real hover measurement, 134 tests passing.
- Week 3 Step C complete: energy per mission phase (takeoff, outbound, inspection, return, landing) with wind-dependent air speed and drag, flyable check, ASSUMED drone values, 148 tests passing.
- Week 3 Step D complete: remaining battery, reserve, ASSUMED 30% model error, verdict FEASIBLE/MARGINAL/NOT FEASIBLE with reasons, first end-to-end chain (land, route, saved forecast, planning wind, energy), 159 tests passing.
