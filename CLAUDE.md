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
- perception/          image_basics (load, quality gates), synthetic (SYNTHETIC test scenes, not real
                       photos), landing_areas (ground resolution, smooth-area mask, candidate search),
                       hazard_check (hazard detection, candidate-vs-hazard distance/status),
                       landing_monitor (re-check across a descent, worst-case decision)
- config/settings.json sections: battery, drone, wind, weather, perception, mission (all ASSUMED values)
- data/                saved forecast, sample route and plan (SIMULATED example land), images/real/
                       (gitignored, for real test photos)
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
- Perception (Steps A-D) only works on a single RGB camera: it can tell flat-looking, evenly-lit,
  non-water ground apart from ground with a distinct object on it, but it CANNOT measure real
  depth or slope. A flat painted shape and a real raised object can look identical.
- Perception thresholds (smooth_texture_max, hazard_contrast_threshold, min_hazard_size_m, etc.)
  are tuned against clean SYNTHETIC test images only. A first real test photo (an aerial cemetery
  photo) returned 0% smooth ground, because real grass/lighting texture is far noisier than the
  synthetic scene. These need a dedicated real-photo tuning pass, planned for Week 8.
- The Step D descent monitor's synthetic test sequence is a simplified model: it does not simulate
  real camera zoom as altitude decreases, only a hazard becoming less faint/blended across frames.
  It tests the monitoring DECISION LOGIC correctly; it is not a physically exact optical simulation.

## Open decisions
- Project name (SKYGUARD is a very common name; paper title should say "decision support",
  not "autonomous"). Real drone parts not chosen yet. Real flying site coordinates.
- Single-window installer is a Week 8 stretch goal.
- Real-photo threshold tuning for perception: deferred to Week 8 testing/evaluation.

## Progress
- Week 1 (done): environment, project structure, Git, Python basics, config file, mission planner.
- Week 2 (done): Open-Meteo forecast, wind at flight height, headwind/crosswind per leg, flight window,
  planning wind with margin, live/saved forecast with age check.
- Week 3 (done): battery, hover power, energy per mission phase with wind, feasibility verdict. 159 tests.
- Week 4 (done): computer vision and environmental perception (OpenCV). Step A: image quality gates.
  Step B: candidate landing-area search (smoothness + colour). Step C: hazard detection (contrast +
  fill-ratio) and candidate-vs-hazard distance/status. Step D: descent monitor, worst-case-across-
  frames decision (CONTINUE_DESCENT / HOLD_AND_REASSESS / ABORT_LANDING). 208 tests.
- Week 5 (next): AI risk assessment, combining energy feasibility + wind + perception verdict.
- Later: recovery decision engine, Monte Carlo comparison (fixed threshold vs energy-only vs
  multi-factor), Streamlit dashboard, documentation, optional installer.

## Repo
- GitHub: https://github.com/chinmaypardikar/skyguard-rescue (private).
- Week 5 Step A complete: risk_assessment package, combine_risk_levels() (worst-case-across-factors, mandatory-safety rule), energy_risk_level() translating the Week 3 feasibility verdict, assess_mission_risk() tying them together, 222 tests passing.
- Week 5 Step B complete: wind risk factor from planning_wind() (mandatory CRITICAL on limit violation, otherwise fraction-of-limit thresholds), new risk_assessment settings section (wind_medium_fraction, wind_high_fraction), assess_mission_risk() now combines energy+wind, 230 tests passing.
- Week 5 Step C complete: perception risk factor from the Week 4 descent-monitor decision, OPTIONAL in assess_mission_risk() since it's only known once a landing is under way, 237 tests passing.
- Week 5 Step D complete: SIMULATED telemetry risk factors (GPS, comms, sensors - 0-100 quality scores, all optional, all clearly labeled SIMULATED since no real drone/telemetry exists yet). assess_mission_risk() now combines energy+wind+optional perception+optional telemetry. Week 5 (risk assessment) complete: Steps A-D. 247 tests passing.
