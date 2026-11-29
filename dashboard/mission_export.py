"""
Week 7 Step E4: export a SKYGUARD RESCUE mission plan as a QGroundControl
.plan file, and (on macOS) open it directly in QGroundControl.

IMPORTANT - what this module does and does NOT do:
- It only writes a JSON file to disk, in the format QGroundControl reads.
- "Opening" the file just asks the operating system to launch QGroundControl
  with that file (the same as double-clicking it in Finder) - this is file
  handling on the operator's own computer, nothing more.
- This module NEVER connects to a drone, a flight controller, or sends any
  command anywhere. Uploading the mission to the real Pixhawk, arming, and
  starting the mission are separate, deliberate actions the operator takes
  inside QGroundControl itself.
"""

import json
import subprocess
from datetime import datetime
from pathlib import Path

from dashboard.geo import local_xy_to_latlon

MAV_CMD_NAV_WAYPOINT = 16
MAV_FRAME_GLOBAL_RELATIVE_ALT = 3

# Exporting a mission is the hand-off point toward a real flight, so it
# re-uses the SAME risk/decision result already shown on the dashboard -
# this is a display/gating decision only; it does not change the risk
# assessment itself.
EXPORT_BLOCKING_DECISIONS = {"REQUEST_HUMAN_INTERVENTION"}
EXPORT_BLOCKING_RISK_LEVELS = {"CRITICAL"}
EXPORT_CAUTION_DECISIONS = {"REROUTE", "RETURN_HOME", "CONSIDER_ALTERNATIVE_RECOVERY_LOCATION"}
EXPORT_CAUTION_RISK_LEVELS = {"MEDIUM", "HIGH"}


def export_gate_status(decision, overall_risk):
    """
    Pure function: decide whether exporting this mission to
    QGroundControl should be BLOCKED (not offered at all), allowed only
    with CAUTION (operator must explicitly acknowledge the risk first),
    or OK to offer directly.
    """
    if decision in EXPORT_BLOCKING_DECISIONS or overall_risk in EXPORT_BLOCKING_RISK_LEVELS:
        return "BLOCKED"
    if decision in EXPORT_CAUTION_DECISIONS or overall_risk in EXPORT_CAUTION_RISK_LEVELS:
        return "CAUTION"
    return "OK"


def build_qgc_plan_dict(plan, home_lat, home_lon, cruise_speed_ms=5.0):
    """
    Build a QGroundControl .plan file (as a plain dict, ready for
    json.dump) from a mission_planning.planner.plan_mission() result and
    the real-world latitude/longitude of this mission's local-coordinate
    origin (0, 0).

    Every waypoint in the plan (HOME, survey points, RETURN) becomes one
    simple NAV_WAYPOINT mission item at the mission's flight altitude.
    """
    altitude_m = plan["spacing"]["altitude_m"]

    items = []
    for i, wp in enumerate(plan["waypoints"]):
        lat, lon = local_xy_to_latlon(wp["x"], wp["y"], home_lat, home_lon)
        items.append({
            "AMSLAltAboveTerrain": None,
            "Altitude": altitude_m,
            "AltitudeMode": 1,
            "autoContinue": True,
            "command": MAV_CMD_NAV_WAYPOINT,
            "doJumpId": i + 1,
            "frame": MAV_FRAME_GLOBAL_RELATIVE_ALT,
            "params": [0, 0, 0, None, lat, lon, altitude_m],
            "type": "SimpleItem",
        })

    return {
        "fileType": "Plan",
        "version": 1,
        "groundStation": "QGroundControl",
        "mission": {
            "cruiseSpeed": cruise_speed_ms,
            "hoverSpeed": cruise_speed_ms,
            "firmwareType": 3,
            "vehicleType": 2,
            "version": 2,
            "items": items,
            "plannedHomePosition": [home_lat, home_lon, altitude_m],
            "globalPlanAltitudeMode": 1,
        },
        "geoFence": {"circles": [], "polygons": [], "version": 2},
        "rallyPoints": {"points": [], "version": 2},
    }


def export_plan_file(plan, home_lat, home_lon, output_dir=None, cruise_speed_ms=5.0):
    """
    Write a QGroundControl .plan file to disk for this mission and
    return its Path. Pure file-writing - no drone connection.
    """
    if output_dir is None:
        output_dir = Path(__file__).resolve().parent.parent / "data" / "missions"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = output_dir / f"mission_{timestamp}.plan"

    plan_dict = build_qgc_plan_dict(plan, home_lat, home_lon, cruise_speed_ms)
    path.write_text(json.dumps(plan_dict, indent=2))
    return path


def open_in_qgroundcontrol(path):
    """
    Ask macOS to open the given .plan file with QGroundControl (same as
    double-clicking the file in Finder). Returns True if the command was
    issued, False if that failed (e.g. QGroundControl isn't installed,
    or this isn't macOS). Never connects to a drone - only opens a file
    in an application on this computer.
    """
    try:
        subprocess.run(["open", "-a", "QGroundControl", str(path)], check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return False
