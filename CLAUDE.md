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
- Risk levels, low to high severity: LOW, MEDIUM, HIGH, CRITICAL. Overall risk is always the
  SINGLE WORST factor among whatever is being combined, never an average (mandatory safety rule).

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
- risk_assessment/     risk_levels (combine_risk_levels, worst-case rule), energy_risk, wind_risk,
                       perception_risk (optional), telemetry_risk (SIMULATED GPS/comms/sensors,
                       optional), mission_risk (assess_mission_risk, ties all factors together)
- recovery/            decision_engine (basic_recovery_decision risk->decision mapping, checks
                       RETURN_HOME against energy feasibility and CONSIDER_ALTERNATIVE_RECOVERY_
                       LOCATION against landing-candidate safety, human-readable explanation field)
- config/settings.json sections: battery, drone, wind, weather, perception, mission,
                       risk_assessment (all ASSUMED values)
- dashboard/           Streamlit web UI (Week 7): app.py (pages/tabs), data.py (pure data-assembly
                       + the real run_mission_for_area() pipeline call), geo.py (lat/lon <-> local
                       metres, centroid, bounding-box size check), area_select.py (folium drawn-
                       area extraction, longitude un-wrapping)
- data/                saved forecast (demo site + separate custom-area cache), sample route and
                       plan (SIMULATED example land), images/real/ (gitignored, for real test photos)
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
- GPS/navigation quality, communication link status, and sensor uncertainty (Week 5 Step D) have
  NO real telemetry behind them yet - they are SIMULATED 0-100 scores, and the risk thresholds
  that turn them into LOW/MEDIUM/HIGH/CRITICAL are ASSUMED placeholders. These must be replaced
  with real telemetry readings and recalibrated thresholds once the drone and its sensors exist.
- The risk-level thresholds in general (wind_medium_fraction, wind_high_fraction,
  telemetry_critical_below, etc.) are rule-based ASSUMED cut-offs, not derived from data. The
  Week 6/research plan to compare fixed-threshold vs energy-only vs multi-factor decisions is
  partly about testing whether these cut-offs are reasonable.
- Week 6's RETURN_HOME energy check reuses the pre-flight assess_energy() verdict for the whole
  mission (including the return leg), not a live recompute from the drone's current position and
  remaining battery. A genuine live RTH feasibility check needs real telemetry, which does not
  exist yet (see the telemetry limitations above).
- The dashboard only checks weather BEFORE take-off (a one-time forecast snapshot for the planned
  flight window). It has no live connection to the drone or to live weather during an actual
  flight - gusts picking up mid-mission would not be detected. Real in-flight monitoring would
  need real onboard telemetry and a live polling loop, neither of which exist yet.
- Each weather cache file (data/weather_latest.json, data/weather_custom_area.json) holds only
  ONE location's forecast at a time - testing two different custom areas back-to-back overwrites
  the custom-area cache each time, though it no longer touches the demo site's own cache.

## Open decisions
- Project name (SKYGUARD is a very common name; paper title should say "decision support",
  not "autonomous").
- Real drone parts: purchase list drafted for the professor to order (frame, EMAX MT2213 935KV
  motors, ESCs, Pixhawk 2.4.8 + GPS, RadioMaster TX16S, SiK telemetry, battery, Raspberry Pi +
  camera - roughly EUR 500-650). Still undecided: 3S + 10-inch propellers vs 4S + 8-inch
  propellers (the motor's own label only allows these two exact pairings) - needs to be decided
  and settings.json's battery.cells / prop_diameter_m updated to match before real flight tests.
- Real flying site: config/settings.json's example weather site is now the user's own university
  coordinates (51.4961, 10.8089), not an arbitrary placeholder - still not necessarily the exact
  real test-flight spot.
- Single-window installer is a Week 8 stretch goal.
- Real-photo threshold tuning for perception: deferred to Week 8 testing/evaluation.
- Real GPS/communication/sensor telemetry integration: deferred until hardware exists.

## Progress
- Week 1 (done): environment, project structure, Git, Python basics, config file, mission planner.
- Week 2 (done): Open-Meteo forecast, wind at flight height, headwind/crosswind per leg, flight window,
  planning wind with margin, live/saved forecast with age check.
- Week 3 (done): battery, hover power, energy per mission phase with wind, feasibility verdict. 159 tests.
- Week 4 (done): computer vision and environmental perception (OpenCV). Step A: image quality gates.
  Step B: candidate landing-area search (smoothness + colour). Step C: hazard detection (contrast +
  fill-ratio) and candidate-vs-hazard distance/status. Step D: descent monitor, worst-case-across-
  frames decision (CONTINUE_DESCENT / HOLD_AND_REASSESS / ABORT_LANDING). 208 tests.
- Week 5 (done): AI risk assessment. Step A: combine_risk_levels() (worst-case rule) + energy
  factor. Step B: wind factor (mandatory CRITICAL on limit violation, else fraction-of-limit).
  Step C: perception factor (optional, landing only). Step D: SIMULATED GPS/comms/sensor factors
  (optional, 0-100 quality scores). assess_mission_risk() combines all of them. 247 tests.
- Week 6 (done): recovery decision engine. Step A: basic_recovery_decision() maps overall risk
  (LOW/MEDIUM/HIGH/CRITICAL) to CONTINUE_MISSION/REROUTE/RETURN_HOME/REQUEST_HUMAN_INTERVENTION.
  Step B: RETURN_HOME is checked against the energy feasibility verdict; NOT FEASIBLE escalates to
  CONSIDER_ALTERNATIVE_RECOVERY_LOCATION. Step C: that in turn is checked against landing-candidate
  safety data; no CLEAR candidate (or no data) escalates to REQUEST_HUMAN_INTERVENTION. Step D:
  a single human-readable explanation field is added for the pilot/dashboard. 272 tests.
- Week 7 (done): Streamlit dashboard (dashboard/app.py, dashboard/data.py, dashboard/geo.py,
  dashboard/area_select.py), wiring every module together end-to-end into one web UI.
  - Example demo mission tab: runs the full chain (weather -> mission plan -> energy -> risk ->
    recovery) for a fixed SIMULATED example land shape, offline by default (reads the last saved
    forecast; refresh with `python -m weather.service`).
  - "Draw your own area" tab: an interactive map (folium + streamlit-folium) where the operator
    draws a real polygon/rectangle; it is converted to local metres around the drawn area's OWN
    centroid (not a fixed site - matters when testing areas far from the example site), and run
    through the same full chain with LIVE weather for that exact location (falling back to a
    saved forecast if the live fetch fails).
  - check_area_size(): rejects/flags an area whose real-world bounding box exceeds
    mission.max_area_side_m BEFORE planning or fetching weather (a shape drawn while zoomed far
    out on the map can look small on screen but span kilometres - this used to produce a
    nonsensical multi-day flight-duration result instead of a clear message).
  - Demo site and custom-area live fetches use SEPARATE saved-forecast cache files
    (data/weather_latest.json vs data/weather_custom_area.json) so testing a custom area in a
    different city never overwrites the demo mission's own saved forecast.
  - Live custom-area fetches ask Open-Meteo for 3 days of hourly data (LIVE_FORECAST_DAYS), not
    the 1-day default, so an arbitrary planned take-off time + flight duration reliably fits
    inside the fetched forecast window.
  - check_planned_start_time(): an optional date/time picker lets the operator choose their own
    planned take-off time; a warning (not a hard block) appears if that time is more than
    MAX_RELIABLE_FORECAST_DAYS (3) days away, since forecasts that far out are less accurate and
    the live fetch may not even cover them yet.
  - battery_color_level(): a friendly GREEN/YELLOW/ORANGE/RED battery read-out (using the
    project's own battery.warning_threshold_percent / return_home_threshold_percent /
    reserve_percent cut-offs, not new numbers), with wording that changes to match the colour
    band instead of always saying "comfortably above the reserve".
  - wind_medium_fraction raised 0.5 -> 0.65 and wind_high_fraction 0.8 -> 0.9 (config/
    settings.json, risk_assessment section) after noticing routine light gusts (well within what
    real drones fly in daily) were triggering MEDIUM wind risk / REROUTE too readily.
  - config/settings.json's example weather site moved from the original placeholder (52.52,
    13.41, Berlin) to the user's own university coordinates (51.4961, 10.8089).
  - 327 tests.
- Week 8 (next): hardware purchasing decided and ordered (see "Open decisions"); final
  testing/polish; real-photo perception threshold tuning; planning real telemetry integration
  once hardware exists; requirements.txt; final documentation and demo.
- Later: Monte Carlo comparison (fixed threshold vs energy-only vs multi-factor).

## Repo
- GitHub: https://github.com/chinmaypardikar/skyguard-rescue (private).
## Standalone Mac app (Week 8 stretch goal) - DONE

Entry point: run_app.py (launches the Streamlit dashboard via streamlit.web.cli,
forces production mode, and pre-imports the project's own top-level packages so
PyInstaller's analyzer can trace them).

Install PyInstaller once per machine:
python -m pip install pyinstaller

Full working build command (run from the project root, with the venv active):
pyinstaller --name SkyguardRescue --onedir --windowed --add-data "dashboard:dashboard" --add-data "config:config" --add-data "app:app" --add-data "energy_prediction:energy_prediction" --add-data "mission_planning:mission_planning" --add-data "recovery:recovery" --add-data "risk_assessment:risk_assessment" --add-data "weather:weather" --add-data "data:data" --copy-metadata streamlit --collect-data streamlit --hidden-import streamlit.runtime.scriptrunner.magic_funcs --collect-all folium --collect-all streamlit_folium run_app.py

Output: dist/SkyguardRescue.app. Run it with "open dist/SkyguardRescue.app" (if
that fails with a Launch Services error like -1712, run the binary directly
instead: ./dist/SkyguardRescue.app/Contents/MacOS/SkyguardRescue).

Known fixes baked into this build (don't remove without re-testing):
- --add-data for every top-level project package, not just dashboard/config:
  PyInstaller never scans dashboard/app.py's own imports since it's bundled as
  raw data, not analyzed code.
- run_app.py forces STREAMLIT_GLOBAL_DEVELOPMENT_MODE=false and pre-imports
  app.config, otherwise Streamlit opens the wrong port, or Python confuses the
  real "app" package with dashboard/app.py itself (same filename).
- --copy-metadata/--collect-data streamlit and --collect-all for
  folium/streamlit_folium: these ship extra non-code files PyInstaller misses by
  default.
- dashboard/mission_export.py saves exported .plan files to
  ~/SkyguardRescue Missions/ (not a path relative to the module's own file),
  since that location would be hidden inside the app bundle when packaged.

Running tests: use "python -m pytest", not bare "pytest" - bare pytest does not
reliably add the project root to Python's import path, which makes every
top-level package (app, dashboard, weather, etc.) fail to import even though
nothing is actually broken.

Windows build: not started yet - deferred per project owner's own choice
("do Mac first, Windows later").

