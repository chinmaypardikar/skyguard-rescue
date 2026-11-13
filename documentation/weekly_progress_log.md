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

## Week 4
Computer vision and environmental perception (OpenCV), four steps:
- Step A: image loading, resizing, quality gates (brightness hard limit; contrast/detail warnings).
- Step B: candidate landing-area search - ground resolution from altitude/FOV, smooth-area mask
  (texture, edges, brightness, water-colour exclusion), candidate search via distance transform.
- Step C: hazard detection - local-vs-wide contrast, connected-component blobs, fill-ratio filter
  to reject thin boundary outlines, distance check using the REQUIRED landing radius (not the
  achieved clearance), CLEAR / HAZARD_NEARBY / HAZARD_OVERLAP verdict per candidate.
- Step D: descent monitor - re-runs the Step B/C check on the same target across a sequence of
  descent frames; decision uses the WORST status seen across all frames (never an average, never
  just the last frame) - CONTINUE_DESCENT / HOLD_AND_REASSESS / ABORT_LANDING.
208 tests. All test images SYNTHETIC (made by code). A first real aerial photo exposed that the
smoothness/hazard thresholds are tuned to synthetic images only and need real-photo retuning -
deferred to Week 8 as a proper evaluation exercise rather than ad-hoc guessing.
