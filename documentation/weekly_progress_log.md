# Weekly progress log - SKYGUARD RESCUE

## Week 1
Environment (Python 3.12, virtual environment, Git), project skeleton, Python basics, tests, JSON
files and config. Mission planner for any land shape (polygon tools, camera-based line spacing,
lawnmower waypoints, plan_mission()). 59 tests.

## Week 2
Open-Meteo forecast download, checked parser, wind at flight height, headwind and crosswind per
leg, flight window, planning wind with ASSUMED forecast-error margin, gust and limit flags,
offline fallback with data-age check. 104 tests.

## Week 3
Battery energy (Wh, usable, reserve, logs), hover power from momentum theory with calibration
function, energy per mission phase with wind-dependent air speed and drag, feasibility verdict
(FEASIBLE / MARGINAL / NOT FEASIBLE) with reasons. First end-to-end chain from land to verdict.
159 tests. All drone values SIMULATED or ASSUMED; no real flight data yet.
