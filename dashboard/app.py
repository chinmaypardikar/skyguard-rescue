"""
Week 7 Step E3: SKYGUARD RESCUE mission dashboard - draw your own area.

Adds an interactive map where the operator can draw their own inspection
area (polygon or rectangle) on real-world map tiles, convert it to this
project's local coordinate system, and run the full energy/risk/recovery
chain against it - in addition to the fixed example demo mission.

Run with:  streamlit run dashboard/app.py
"""

import sys
from datetime import datetime
from pathlib import Path

# Streamlit only adds this file's own folder to Python's search path, not
# the whole project folder - add the project root explicitly so
# "dashboard.data" and its own imports (app, energy_prediction, etc.) resolve.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import streamlit as st

from dashboard.area_select import render_area_selector
from dashboard.data import (
    build_route_points,
    check_area_size,
    check_planned_start_time,
    get_demo_plan,
    get_site_home_latlon,
    run_demo_mission,
    run_mission_for_area,
)
from dashboard.geo import bounding_box_span_m, polygon_latlon_to_local
from dashboard.mission_export import export_gate_status, export_plan_file, open_in_qgroundcontrol
from mission_planning.planner import plan_mission

st.set_page_config(page_title="SKYGUARD RESCUE Dashboard", layout="wide")


def render_risk_badge(label, level):
    """Show a risk level as a colored box: green/yellow/red by severity."""
    text = f"{label}: **{level}**"
    if level == "LOW":
        st.success(text)
    elif level == "MEDIUM":
        st.warning(text)
    elif level in ("HIGH", "CRITICAL"):
        st.error(text)
    else:
        st.write(text)


# Streamlit's built-in st.success/warning/error boxes only give 3 colors
# (green/yellow/red), but battery_color_level() has 4 bands (adding ORANGE
# as its own in-between step), so this draws a small colored box by hand.
BATTERY_BOX_STYLES = {
    "GREEN": {"bg": "#1b4332", "fg": "#95d5b2"},
    "YELLOW": {"bg": "#4d3800", "fg": "#ffe066"},
    "ORANGE": {"bg": "#4a2e05", "fg": "#ffb366"},
    "RED": {"bg": "#4a1113", "fg": "#ff8a8a"},
}


def render_battery_status(result):
    """Show a friendly, color-coded battery summary: percent remaining,
    the Wh behind that number, and the safety reserve it's compared
    against - using the same GREEN/YELLOW/ORANGE/RED color scale as
    battery_color_level()."""
    level = result.get("battery_color_level")
    remaining_wh = result.get("remaining_worst_case_wh")
    reserve_wh = result.get("reserve_energy_wh")
    if level is None or remaining_wh is None or reserve_wh is None:
        return

    style = BATTERY_BOX_STYLES.get(level, BATTERY_BOX_STYLES["YELLOW"])
    comparisons = {
        "GREEN": f"comfortably above the {reserve_wh:.1f} Wh safety reserve",
        "YELLOW": f"above the {reserve_wh:.1f} Wh safety reserve, but getting low - worth keeping an eye on",
        "ORANGE": f"close to the {reserve_wh:.1f} Wh safety reserve - you should already be heading home at this level",
        "RED": f"BELOW the {reserve_wh:.1f} Wh safety reserve - not safe to continue as planned",
    }
    comparison = comparisons.get(level, comparisons["YELLOW"])
    message = (
        f"Even in the worst-case energy estimate, you'd land with "
        f"<b>{result['remaining_worst_case_percent']:.0f}%</b> battery remaining "
        f"(~{remaining_wh:.1f} Wh) - {comparison}."
    )
    st.markdown(
        f'<div style="background-color:{style["bg"]}; color:{style["fg"]}; '
        f'padding:0.75rem 1rem; border-radius:0.5rem; margin-bottom:0.5rem;">{message}</div>',
        unsafe_allow_html=True,
    )


def render_route_map(plan):
    """Draw the mission's inspection-area boundary, flight path, and
    waypoints (colored by type) as a 2D local-coordinate map."""
    route = build_route_points(plan)

    fig, ax = plt.subplots(figsize=(3.5, 3.5))

    land_x = [p[0] for p in route["land_boundary"]]
    land_y = [p[1] for p in route["land_boundary"]]
    ax.plot(land_x, land_y, color="tab:blue", linewidth=1.5, label="Inspection area boundary")

    for leg in route["legs"]:
        ax.plot([leg["x1"], leg["x2"]], [leg["y1"], leg["y2"]], color="tab:orange", linewidth=1)

    type_colors = {"HOME": "tab:green", "RETURN": "tab:red"}
    for wp_type in sorted({wp["type"] for wp in route["waypoints"]}):
        points = [wp for wp in route["waypoints"] if wp["type"] == wp_type]
        ax.scatter(
            [wp["x"] for wp in points], [wp["y"] for wp in points],
            color=type_colors.get(wp_type, "tab:gray"), label=wp_type, s=40, zorder=3,
        )

    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title("Mission route (local coordinates)")
    ax.legend(loc="best", fontsize=8)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)

    st.pyplot(fig, use_container_width=False)


def render_mission_result(result):
    """Show one mission's energy/risk/recovery results. Shared by both
    the demo mission and a custom drawn-area mission."""
    if "error" in result:
        st.error(result["error"])
        st.info(
            "If this is a weather error, try running `python -m weather.service` "
            "once to refresh the saved forecast, then reload this page."
        )
        return

    location_text = ""
    if result.get("forecast_latitude") is not None:
        location_text = (
            f" Location: {result['forecast_latitude']:.4f}, {result['forecast_longitude']:.4f}."
        )
    st.caption(
        f"Weather: {result['forecast_source']}, {result['forecast_age_hours']:.1f} h old."
        f"{location_text} Planned take-off: {result['take_off_time']}."
    )

    if not result["forecast_usable"] or result["forecast_warnings"]:
        warning_lines = result["forecast_warnings"] or [
            f"Forecast is {result['forecast_age_hours']:.1f} hours old and may not be "
            "current enough for a live flight decision."
        ]
        st.warning(
            "STALE/FLAGGED WEATHER DATA - the numbers below use an old or flagged "
            "forecast, not a live reading:\n\n"
            + "\n".join(f"- {line}" for line in warning_lines)
        )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Battery remaining (worst case)", f"{result['remaining_worst_case_percent']:.0f}%")
    wind_display = f"{result['wind_speed_ms']:.1f} m/s"
    if result.get("wind_gust_ms") is not None:
        wind_display += f" (gust {result['wind_gust_ms']:.1f})"
    col2.metric("Planning wind speed", wind_display)
    col3.metric("Energy verdict", result["energy_verdict"])
    col4.metric("Overall risk", result["overall_risk"])

    st.subheader("Risk breakdown")
    risk_col1, risk_col2, risk_col3 = st.columns(3)
    with risk_col1:
        render_risk_badge("Energy risk", result["energy_risk_level"])
    with risk_col2:
        render_risk_badge("Wind risk", result["wind_risk_level"])
    with risk_col3:
        render_risk_badge("Overall risk", result["overall_risk"])
    if result["driving_factors"]:
        st.write(f"Driving factor(s): **{', '.join(result['driving_factors'])}**")

    st.subheader("Recovery recommendation")
    decision = result["decision"]
    if decision == "CONTINUE_MISSION":
        st.success(f"Decision: {decision}")
    elif decision in ("REROUTE", "RETURN_HOME"):
        st.warning(f"Decision: {decision}")
    else:
        st.error(f"Decision: {decision}")
    st.write(result["explanation"])

    with st.expander("Energy assessment reasons"):
        render_battery_status(result)
        # The LAST reason is always the Wh-based summary sentence - now
        # covered above by the colored battery box. Show any OTHER reasons
        # (e.g. a leg being physically unflyable in the wind) so that info
        # isn't lost, without repeating the same Wh fact twice.
        for reason in result["energy_reasons"][:-1]:
            st.write(f"- {reason}")


def render_export_button(result, plan, home_lat, home_lon, key_prefix):
    """Offer to export this mission as a QGroundControl .plan file and
    open it there - gated by the SAME risk/decision result shown above.
    This never connects to a drone: it only writes a file and asks the
    OS to open QGroundControl with it. Uploading to the Pixhawk, arming,
    and starting the mission all stay separate, manual actions the
    operator takes inside QGroundControl itself."""
    if "error" in result:
        return

    decision = result.get("decision")
    risk = result.get("overall_risk")
    gate = export_gate_status(decision, risk)

    st.divider()
    st.subheader("Export to QGroundControl")
    st.caption(
        "Writes this mission as a QGroundControl .plan file and opens it there. "
        "This does NOT connect to a drone or start any flight - you still upload "
        "to the Pixhawk and arm/start the mission yourself, inside QGroundControl."
    )

    if gate == "BLOCKED":
        st.error(
            f"Export blocked: overall risk is {risk} and the recommendation is "
            f"{decision}. Resolve this before exporting a mission to fly."
        )
        return

    proceed = True
    if gate == "CAUTION":
        proceed = st.checkbox(
            f"I understand the risk ({risk} risk, recommendation: {decision}) "
            "and want to export this mission anyway.",
            key=f"{key_prefix}_export_ack",
        )

    if not proceed:
        return

    if st.button("Export mission to QGroundControl", key=f"{key_prefix}_export_button"):
        path = export_plan_file(plan, home_lat, home_lon)
        opened = open_in_qgroundcontrol(path)
        st.success(f"Mission file saved: {path}")
        if opened:
            st.info("Opening QGroundControl with this mission now...")
        else:
            st.warning(
                "Could not automatically open QGroundControl (is it installed on this "
                "Mac?). You can open the file below manually in QGroundControl instead."
            )
        with open(path, "rb") as f:
            st.download_button(
                "Download .plan file", f, file_name=path.name, key=f"{key_prefix}_export_download"
            )


st.title("SKYGUARD RESCUE - Mission Dashboard")
st.caption("Advice-only decision support. This software never controls the drone.")

tab_demo, tab_custom = st.tabs(["Example demo mission", "Draw your own area"])

with tab_demo:
    demo_plan = get_demo_plan()
    demo_result = run_demo_mission()
    render_mission_result(demo_result)
    st.divider()
    st.subheader("Mission map")
    st.caption(
        "Local coordinates in metres (origin = home point). SIMULATED example mission."
    )
    render_route_map(demo_plan)
    demo_home_lat, demo_home_lon = get_site_home_latlon()
    render_export_button(demo_result, demo_plan, demo_home_lat, demo_home_lon, key_prefix="demo")

with tab_custom:
    st.subheader("Draw your inspection area on the map")
    st.caption(
        "1) Use the polygon or rectangle tool (top-left of the map) to draw your inspection "
        "area. 2) Click anywhere on the map to mark where YOU will stand with the drone - "
        "that becomes the take-off/return point, so it's never placed somewhere you can't "
        "actually reach (the middle of a lake, a restricted area, etc.). Weather is fetched "
        "LIVE from Open-Meteo for this area's location (falling back to the last saved "
        "forecast if live fails)."
    )

    home_lat, home_lon = get_site_home_latlon()
    drawn_latlon, launch_point = render_area_selector(home_lat, home_lon)

    if not drawn_latlon:
        st.info("Draw a polygon or rectangle on the map above to select an inspection area.")
    elif not launch_point:
        st.warning(
            "Area drawn. Now click anywhere on the map to mark your launch/return point "
            "(where you'll actually stand with the drone) before running the analysis."
        )
    else:
        # Use the operator's own clicked launch point as the local-coordinate
        # origin - NOT the drawn area's centroid. The area being inspected
        # (a lake, a restricted zone, a rooftop, etc.) may not be somewhere
        # the operator can physically stand, so the HOME/RETURN point must
        # be wherever they actually place the drone, never guessed from the
        # area's shape.
        area_lat, area_lon = launch_point
        local_points = polygon_latlon_to_local(drawn_latlon, area_lat, area_lon)
        width_m, height_m = bounding_box_span_m(local_points)
        size_error = check_area_size(local_points)

        if size_error:
            st.warning(
                f"Drew an area with {len(drawn_latlon)} corners, about "
                f"{width_m:.0f} m \u00d7 {height_m:.0f} m.\n\n{size_error}"
            )
        else:
            st.success(
                f"Drew an area with {len(drawn_latlon)} corners, about "
                f"{width_m:.0f} m \u00d7 {height_m:.0f} m. Ready to run analysis."
            )

            st.caption("Planned flight time (defaults to now):")
            time_col1, time_col2 = st.columns(2)
            with time_col1:
                planned_date = st.date_input("Date", value=datetime.now().date())
            with time_col2:
                planned_time = st.time_input(
                    "Take-off time", value=datetime.now().time().replace(second=0, microsecond=0)
                )
            planned_start = datetime.combine(planned_date, planned_time)

            start_warning = check_planned_start_time(planned_start)
            if start_warning:
                st.warning(start_warning)

            if st.button("Run analysis for this area"):
                plan = plan_mission(local_points)
                custom_result = run_mission_for_area(
                    local_points, latitude=area_lat, longitude=area_lon, offline=False,
                    planned_start=planned_start,
                )
                st.session_state["custom_plan"] = plan
                st.session_state["custom_result"] = custom_result
                st.session_state["custom_area_lat"] = area_lat
                st.session_state["custom_area_lon"] = area_lon

            if "custom_result" in st.session_state:
                render_mission_result(st.session_state["custom_result"])
                st.divider()

                st.subheader("Mission map")
                render_route_map(st.session_state["custom_plan"])
                render_export_button(
                    st.session_state["custom_result"],
                    st.session_state["custom_plan"],
                    st.session_state["custom_area_lat"],
                    st.session_state["custom_area_lon"],
                    key_prefix="custom",
                )

st.divider()
st.caption("Real module output above. Weather/energy/risk/recovery results use real modules; see CLAUDE.md for known limitations.")
