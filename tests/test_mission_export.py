import json
import time

from dashboard.mission_export import build_qgc_plan_dict, export_plan_file, export_gate_status


def _sample_plan():
    return {
        "spacing": {"altitude_m": 30.0},
        "waypoints": [
            {"id": 0, "type": "HOME", "x": 0.0, "y": 0.0, "line": None},
            {"id": 1, "type": "SURVEY", "x": 10.0, "y": 0.0, "line": 0},
            {"id": 2, "type": "RETURN", "x": 0.0, "y": 0.0, "line": None},
        ],
    }


def test_build_qgc_plan_dict_has_one_item_per_waypoint():
    plan = _sample_plan()
    result = build_qgc_plan_dict(plan, home_lat=51.0, home_lon=10.0)
    assert len(result["mission"]["items"]) == 3


def test_build_qgc_plan_dict_home_waypoint_matches_home_position():
    plan = _sample_plan()
    result = build_qgc_plan_dict(plan, home_lat=51.0, home_lon=10.0)
    home_item = result["mission"]["items"][0]
    assert home_item["params"][4] == 51.0
    assert home_item["params"][5] == 10.0


def test_build_qgc_plan_dict_uses_mission_altitude():
    plan = _sample_plan()
    result = build_qgc_plan_dict(plan, home_lat=51.0, home_lon=10.0)
    for item in result["mission"]["items"]:
        assert item["Altitude"] == 30.0


def test_build_qgc_plan_dict_planned_home_position_set():
    plan = _sample_plan()
    result = build_qgc_plan_dict(plan, home_lat=51.5, home_lon=10.5)
    assert result["mission"]["plannedHomePosition"] == [51.5, 10.5, 30.0]


def test_build_qgc_plan_dict_file_type_is_plan():
    plan = _sample_plan()
    result = build_qgc_plan_dict(plan, home_lat=51.0, home_lon=10.0)
    assert result["fileType"] == "Plan"


def test_export_plan_file_writes_valid_json(tmp_path):
    plan = _sample_plan()
    path = export_plan_file(plan, home_lat=51.0, home_lon=10.0, output_dir=tmp_path)
    assert path.exists()
    assert path.suffix == ".plan"
    data = json.loads(path.read_text())
    assert data["fileType"] == "Plan"
    assert len(data["mission"]["items"]) == 3


def test_export_plan_file_each_call_makes_a_new_file(tmp_path):
    plan = _sample_plan()
    path1 = export_plan_file(plan, home_lat=51.0, home_lon=10.0, output_dir=tmp_path)
    time.sleep(1.1)
    path2 = export_plan_file(plan, home_lat=51.0, home_lon=10.0, output_dir=tmp_path)
    assert path1 != path2


def test_export_gate_blocked_on_request_human_intervention():
    assert export_gate_status("REQUEST_HUMAN_INTERVENTION", "HIGH") == "BLOCKED"


def test_export_gate_blocked_on_critical_risk():
    assert export_gate_status("CONTINUE_MISSION", "CRITICAL") == "BLOCKED"


def test_export_gate_caution_on_reroute():
    assert export_gate_status("REROUTE", "MEDIUM") == "CAUTION"


def test_export_gate_caution_on_return_home():
    assert export_gate_status("RETURN_HOME", "HIGH") == "CAUTION"


def test_export_gate_ok_on_continue_mission_low_risk():
    assert export_gate_status("CONTINUE_MISSION", "LOW") == "OK"
