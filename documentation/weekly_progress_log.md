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

## Week 5
AI risk assessment, four steps:
- Step A: risk_assessment package, combine_risk_levels() (single-worst-factor rule, never an
  average), energy_risk_level() translating the Week 3 feasibility verdict.
- Step B: wind_risk_level() from the Week 2 planning-wind result - mandatory CRITICAL if the
  planning wind or gust already exceeds the configured limit, otherwise a fraction-of-limit
  threshold (new risk_assessment settings: wind_medium_fraction, wind_high_fraction).
- Step C: perception_risk_level() from the Week 4 descent-monitor decision. OPTIONAL in
  assess_mission_risk(), since it is only known once a landing is actually under way.
- Step D: SIMULATED GPS/navigation, communication-link, and sensor-uncertainty quality factors
  (0-100 scores, all OPTIONAL, all clearly labelled SIMULATED - there is no real telemetry yet).
assess_mission_risk() ties every factor together with the mandatory worst-case rule and reports
which factor(s) are "driving" the overall risk, for the explanation the dashboard will need.
247 tests. All telemetry values and risk thresholds are SIMULATED/ASSUMED; none are real
measurements.

## Week 6
Recovery decision engine, four steps:
- Step A: basic_recovery_decision() - simplest possible mapping from the Week 5 overall risk level
  to a baseline recommendation (LOW -> CONTINUE_MISSION, MEDIUM -> REROUTE, HIGH -> RETURN_HOME,
  CRITICAL -> REQUEST_HUMAN_INTERVENTION).
- Step B: RETURN_HOME is checked against the energy feasibility verdict from
  energy_prediction.feasibility.assess_energy(). If the verdict is NOT FEASIBLE, the decision
  escalates to CONSIDER_ALTERNATIVE_RECOVERY_LOCATION instead of blindly trusting the risk-level
  mapping.
- Step C: CONSIDER_ALTERNATIVE_RECOVERY_LOCATION is in turn checked against real landing-candidate
  safety data (perception.hazard_check.assess_candidate_safety() results). If no candidate is
  CLEAR - or no safety data is available at all - the decision escalates further to
  REQUEST_HUMAN_INTERVENTION, since it would not be safe to confidently recommend a location that
  has not actually been confirmed safe.
- Step D: a single human-readable "explanation" field is added to the result, combining the
  baseline reason and any escalation notes into one sentence, for the pilot or the Week 7
  dashboard to display.
272 tests. As with Week 5, the energy check reuses the existing pre-flight feasibility verdict
rather than a live, in-flight recompute from the drone's current position - a genuine live RTH
check needs real telemetry, which does not exist yet.
