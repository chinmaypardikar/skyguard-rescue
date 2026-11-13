# CLAUDE.md - SKYGUARD RESCUE project memory

## Project
Master's project: AI-based predictive risk assessment and recovery decision SUPPORT for a
self-built quadcopter. The software ADVISES. It never controls motors and never replaces the
flight controller. The pilot's radio override and the flight controller's failsafes always stay.

Product idea: the operator draws an inspection area (any land shape) and a safe landing point,
reads a pre-flight feasibility report (route, wind, energy, success %), presses take-off, and the
drone flies the inspection and returns to the safe landing point. A landing-area check runs
during descent (an RGB camera can flag hazards but cannot measure slope or depth).

Decisions the engine will make: CONTINUE MISSION, REROUTE, RETURN HOME,
CONSIDER ALTERNATIVE RECOVERY LOCATION, REQUEST HUMAN INTERVENTION.

## Rules
- Mandatory safety rules override any favourable score or average.
- Never connect to or arm a real drone without explicit permission.
- Label simulated data SIMULATED, assumptions ASSUMED, forecasts as forecasts. Never present
  simulated results as real measurements. Never invent training data.
- Validate inputs, handle failures with clear messages, write tests, use pathlib,
  keep settings in config/settings.json (no hard-coded limits in code).
- User is a beginner: explain in simple English, one step at a time, wait for confirmation.
- Explain any command that modifies or deletes files before running it.
- Focus on the project (the user already has drone licence and legal requirements).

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
- Wind direction = direction the wind comes FROM. Headwind > 0 = against the drone.
- Forecast hours are local time of the site. Download times are UTC.
- Energy in Wh, power in W, speeds in m/s, heights in m.

## Module map
- app/                 config loader, Day 2-3 learning code (decision toys, wind statistics, JSON helpers)
- mission_planning/    area, polygon, survey (camera spacing), waypoints (lawnmower), planner (plan_mission)
- weather/             open_meteo (download, parse), wind (height, headwind/crosswind),
                       flight_window (forecast hours, planning wind), service (live/saved/age check)
- energy_prediction/   battery (Wh, usable, reserve, logs), hover (momentum theory, calibration),
                       mission_energy (per phase with wind), feasibility (verdict)
- config/settings.json sections: battery, drone, wind, weather, mission (all ASSUMED values)
- data/                saved forecast, sample route and plan (SIMULATED example land)
- tests/               automated tests (no internet needed)

## Known limitations
- Survey lines run east-west only; concave land is refused; lines end exactly on the boundary;
  route starts at the lowest line, not the one nearest home.
- Wind at flight height is a linear blend of 10 m and 80 m values; gusts only forecast at 10 m;
  one wind value for the whole mission; direction taken from the strongest hour.
- Energy model is an uncalibrated physics baseline (ideal hover power / assumed efficiency).
  Assumed 30% model error. Wind effect on energy probably underestimated. Take-off/landing at
  hover power. Temperature effect on the battery is not modelled (only a cold warning).
- Wind limit, forecast-error margin, camera field of view, cruise speed, battery, drone mass,
  efficiency, drag area, climb/descent rates are ASSUMED placeholders.
- The location in config is an example, not the real flying site.
- No machine-learning model yet: needs real flight data.

## Open decisions
- Project name (SKYGUARD is a very common name; paper title should say "decision support",
  not "autonomous"). Real drone parts not chosen yet. Real flying site coordinates.
- Single-window installer is a Week 8 stretch goal.

## Progress
- Week 1 (done): environment, project structure, Git, Python basics, config file, mission planner.
- Week 2 (done): Open-Meteo forecast, wind at flight height, headwind/crosswind per leg, flight window,
  planning wind with margin, live/saved forecast with age check.
- Week 3 (done): battery, hover power, energy per mission phase with wind, feasibility verdict. 159 tests.
- Week 4 (next): computer vision and environmental perception (OpenCV).
- Later: risk assessment, recovery decision engine, Monte Carlo comparison (fixed threshold vs
  energy-only vs multi-factor), Streamlit dashboard, documentation, optional installer.
- Week 4 Step A complete: OpenCV installed, image loading, resize, image quality gates (brightness) and warnings (contrast, detail), synthetic test scene, perception settings ASSUMED, 176 tests passing.
- Week 4 Step B complete: ground resolution from altitude/FOV, smooth-area mask (texture+edges+brightness+water-colour), candidate search via distance transform, 189 tests passing. Note: this step alone can't tell a solid object from flat ground - that's what Step C is for.
- Week 4 Step C complete: hazard detection via local-vs-wide contrast, connected-component blob extraction, fill-ratio filter to reject boundary outlines, distance check against required (not achieved) landing radius, CLEAR/HAZARD_NEARBY/HAZARD_OVERLAP verdict, 201 tests passing.
- Week 4 Step D complete: descent monitor re-runs candidate+hazard check per frame across a synthetic descent, worst-case-across-frames decision rule (never averaged, never just the last frame), CONTINUE_DESCENT/HOLD_AND_REASSESS/ABORT_LANDING, 208 tests passing. Week 4 (perception) now complete: Steps A-D.
