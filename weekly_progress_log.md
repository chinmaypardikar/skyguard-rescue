# SKYGUARD RESCUE - Weekly Progress Log

Master's project log. Software ADVISES only; it never controls the drone's motors and never
replaces the flight controller or pilot override. See CLAUDE.md for full technical rules,
module map, known limitations and open decisions.

## Week 1
Set up the development environment, project structure and Git repository. Learned basic Python.
Built the config file (config/settings.json, so limits/assumptions live in one place instead of
being hard-coded) and the first version of the mission planner (area, polygon handling, survey
line spacing, lawnmower waypoint pattern).

## Week 2
Added real weather data: downloading and parsing an Open-Meteo forecast, computing wind at flight
height (blend of 10 m and 80 m forecast values), and headwind/crosswind per mission leg. Added the
flight window logic (which forecast hours apply) and a "planning wind" value with a safety margin
added on top of the raw forecast. Added a live/saved-forecast system with an age check, so the
software can tell the operator when weather data is too old to trust.

## Week 3
Built the energy side: battery model (usable energy, safety reserve), hover power using momentum
theory, and per-phase mission energy that accounts for wind. Combined these into a feasibility
verdict (FEASIBLE / MARGINAL / NOT FEASIBLE). 159 tests passing.

## Week 4
Built computer vision / environmental perception using OpenCV, working on SIMULATED synthetic
test images (not yet real photos):
- Step A: image quality gates (brightness, contrast, detail).
- Step B: candidate landing-area search (smooth + evenly coloured ground).
- Step C: hazard detection (contrast + fill-ratio) and candidate-vs-hazard distance/status.
- Step D: a descent monitor that re-checks across multiple frames and makes a worst-case decision
  (CONTINUE_DESCENT / HOLD_AND_REASSESS / ABORT_LANDING).
208 tests passing.

## Week 5
Built the AI risk assessment layer:
- Step A: combine_risk_levels() - the mandatory worst-case rule (overall risk is always the single
  worst factor, never an average) - plus the energy risk factor.
- Step B: wind risk factor (mandatory CRITICAL if a hard wind limit is violated, otherwise a
  fraction-of-limit based LOW/MEDIUM/HIGH).
- Step C: perception risk factor (optional, used only for landing).
- Step D: SIMULATED GPS/communication/sensor-quality risk factors (optional, 0-100 scores with no
  real telemetry behind them yet).
assess_mission_risk() combines all of these into one overall risk level. 247 tests passing.

## Week 6
Built the recovery decision engine (still advice-only):
- Step A: basic_recovery_decision() maps overall risk (LOW/MEDIUM/HIGH/CRITICAL) to
  CONTINUE_MISSION / REROUTE / RETURN_HOME / REQUEST_HUMAN_INTERVENTION.
- Step B: a RETURN_HOME decision is checked against the energy feasibility verdict; if the energy
  model says NOT FEASIBLE, it escalates to CONSIDER_ALTERNATIVE_RECOVERY_LOCATION.
- Step C: that in turn is checked against landing-candidate safety data from Week 4's perception
  work; no clear safe candidate (or no data at all) escalates to REQUEST_HUMAN_INTERVENTION.
- Step D: added a single human-readable explanation field, so a pilot or dashboard can see WHY a
  decision was made, not just the decision code.
272 tests passing.

## Week 7
Built a Streamlit dashboard (dashboard/app.py, dashboard/data.py, dashboard/geo.py,
dashboard/area_select.py) that wires every module above together into one working end-to-end web
application, instead of only separate command-line tests:
- An "Example demo mission" tab runs the full chain (weather -> mission plan -> energy -> risk ->
  recovery) for a fixed SIMULATED example land shape, reading the last saved weather forecast.
- A "Draw your own area" tab lets the operator draw a real inspection area on an interactive map;
  the drawn shape is converted into this project's local-metre coordinate system around its OWN
  centroid, and run through the same full chain using LIVE weather fetched for that exact
  location (falling back to a saved forecast if the live fetch fails).
- Added an area-size check that rejects/flags an area whose real-world size is too large BEFORE
  running any analysis, with an immediate, clear message (a shape that looks small while zoomed
  out on the map can actually span kilometres).
- Gave the demo mission and custom-area live fetches separate saved-forecast files, so testing a
  custom area somewhere else never overwrites the demo mission's own saved weather.
- Added an optional date/time picker so the operator can choose a planned take-off time, with a
  warning (not a hard block) if that time is more than 3 days away, since forecasts that far out
  are known to be less reliable.
- Added a wind gust reading next to wind speed on the dashboard, after noticing gusts (not steady
  wind) were sometimes the real driver of a HIGH wind risk result.
- Added a friendly GREEN / YELLOW / ORANGE / RED battery status read-out (percentage and Wh) using
  the project's own real battery thresholds, with wording that correctly matches each colour band.
- Tuned the wind risk thresholds (wind_medium_fraction, wind_high_fraction) after noticing routine
  light/moderate gusts - well within what real drones fly in daily - were triggering MEDIUM wind
  risk and a REROUTE suggestion too readily.
- Moved the example site's weather location to the user's own university coordinates, so the demo
  mission's weather is locally meaningful rather than an arbitrary placeholder city.
- Drafted a priced hardware purchase list (frame, motors, ESCs, flight controller, GPS,
  transmitter, telemetry radio, battery, Raspberry Pi + camera) for the professor to order; the
  exact 3S+10-inch vs 4S+8-inch motor/propeller/battery pairing is still an open decision (see
  CLAUDE.md).
327 tests passing.

## Week 8 (next)
Hardware purchasing decision finalised and ordered; final testing and polish; real-photo
perception threshold tuning (the Week 4 perception thresholds were tuned on synthetic images
only); planning real telemetry integration once hardware exists; a requirements.txt file for
teammates; final documentation and demo.
