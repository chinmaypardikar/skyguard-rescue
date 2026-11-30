"""
Week 7 Step E2 (+ Step E5): interactive map with a drawing tool for
selecting an inspection area, AND an explicit "arm, then click" way to
mark the operator's own launch/return point.

Why only the FIRST click sets the launch point: the Leaflet.draw tool
used for drawing the inspection area ALSO reports every vertex click as
an ordinary map click (the same "last_clicked" field used for marking
the launch point). Without gating, drawing a 3+ point polygon would
keep overwriting the launch point with every new vertex. So the launch
point is set from the first click only (while none is set yet) and then
locked - later clicks (polygon vertices) are left alone.

Why a separate click instead of deriving home from the area's shape:
the area being inspected (a lake, a restricted zone, etc.) is often
somewhere the operator cannot physically stand. The home/return point
must be wherever the operator actually places the drone, which only the
operator can mark - it is never guessed from the area's centroid or
corners.

Why the map remembers its own pan/zoom (st.session_state["map_view"]):
every click (and every polygon vertex drawn) makes Streamlit rerun the
whole script and rebuild the map from scratch. Without remembering the
last pan/zoom the operator had, each rebuild would snap back to the
original default view - a jarring "zoom back out" right after zooming
in to place a precise point. Saving the map's own last-reported center
and zoom level, and reusing them on the next build, keeps the view
stable across reruns.

extract_polygon_points(), extract_home_point() and is_new_click() are
pure data parsing - no map library, no Streamlit - so they are tested
the same way as every other module.

render_area_selector() actually draws the interactive map (folium +
streamlit-folium) and ties these pure functions together with Streamlit
session state. This part needs a running Streamlit session and a map
library to execute, so it is exercised by running the dashboard rather
than by a unit test.
"""

import folium
import streamlit as st
from folium.plugins import Draw
from streamlit_folium import st_folium


def normalize_longitude(lon_deg):
    """
    Wrap a longitude back into the valid -180..180 range.

    Leaflet (the map library behind the drawing tool) sometimes returns an
    "unwrapped" longitude like 433.76 instead of 73.76 when the map has
    been panned a long way sideways (e.g. scrolling from Europe to Asia) -
    both numbers point at the same real place, just expressed with extra
    "trips around the globe" added. This undoes that.

    Values already in the valid range are returned completely unchanged
    (not run through the wraparound math), so this never introduces tiny
    floating-point rounding differences for normal points.
    """
    if -180 <= lon_deg <= 180:
        return lon_deg
    return ((lon_deg + 180) % 360) - 180


def extract_polygon_points(map_output):
    """
    Pure function: given the dict returned by st_folium() after a draw
    action, extract the drawn shape's (lat, lon) points in order.

    GeoJSON polygon coordinates are given as [lon, lat] pairs, with the
    first point repeated at the end to close the ring - this function
    swaps the order to (lat, lon), drops that closing duplicate, and
    normalizes any longitude the map library returned "unwrapped" (see
    normalize_longitude()).

    Returns None if nothing usable has been drawn yet (no drawing, wrong
    shape type, or fewer than 3 points).
    """
    drawing = (map_output or {}).get("last_active_drawing")
    if not drawing:
        return None

    geometry = drawing.get("geometry", {})
    if geometry.get("type") != "Polygon":
        return None

    coordinates = geometry.get("coordinates", [[]])[0]
    if len(coordinates) > 1 and coordinates[0] == coordinates[-1]:
        coordinates = coordinates[:-1]

    if len(coordinates) < 3:
        return None

    return [(lat, normalize_longitude(lon)) for lon, lat in coordinates]


def extract_home_point(map_output):
    """
    Pure function: given the dict returned by st_folium(), extract a
    plain map click (which includes polygon-vertex clicks too - this
    function does not know the difference) as a (lat, lon) tuple.

    Returns None if nothing has been clicked yet, or the click data is
    incomplete.
    """
    clicked = (map_output or {}).get("last_clicked")
    if not clicked:
        return None

    lat = clicked.get("lat")
    lon = clicked.get("lng")
    if lat is None or lon is None:
        return None

    return (lat, normalize_longitude(lon))


def is_new_click(current_clicked, previous_clicked):
    """
    Pure function: True only if current_clicked is a real (non-empty)
    click AND it differs from the previous one already seen.

    Needed because streamlit-folium keeps reporting the SAME last click
    across reruns until a genuinely new one happens - without this
    check, arming "set launch point" could immediately reuse an old,
    unrelated click instead of waiting for a fresh one.
    """
    return bool(current_clicked) and current_clicked != previous_clicked


def render_area_selector(default_lat, default_lon, zoom_start=17):
    """
    Render an interactive map with:
      - a drawing tool for the inspection area (polygon/rectangle), and
      - an automatic "first click sets your launch/return point" step,
        which then locks so later clicks (polygon vertices) never
        overwrite it.

    Returns a tuple: (drawn_polygon_latlon_or_None, launch_point_or_None).
    """
    if "launch_point" not in st.session_state:
        st.session_state["launch_point"] = None
    if "prev_last_clicked" not in st.session_state:
        st.session_state["prev_last_clicked"] = None

    launch_point = st.session_state["launch_point"]

    if launch_point and st.button("Reset launch point", key="launch_point_reset_button"):
        st.session_state["launch_point"] = None

        launch_point = None

    center_lat, center_lon = launch_point if launch_point else (default_lat, default_lon)
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_start)

    if launch_point:
        # show=True auto-opens this popup ON the map itself, right at the
        # marker, instead of only showing confirmation text above the map.
        folium.Marker(
            list(launch_point),
            popup=folium.Popup("Your launch / return point", show=True),
            tooltip="Your launch / return point",
            icon=folium.Icon(color="green", icon="home"),
        ).add_to(m)
    else:
        folium.Marker(
            [default_lat, default_lon],
            popup=folium.Popup(
                "Click anywhere on the map to set your launch/return point first.", show=True
            ),
            tooltip="Click the map to set your launch point",
            icon=folium.Icon(color="gray", icon="home"),
        ).add_to(m)

    Draw(
        export=False,
        draw_options={
            "polygon": True,
            "rectangle": True,
            "circle": False,
            "marker": False,
            "circlemarker": False,
            "polyline": False,
        },
        edit_options={"edit": True, "remove": True},
    ).add_to(m)

    output = st_folium(
        m,
        width=None,
        height=500,
        use_container_width=True,
        key="area_selector_map",
        # Only ask streamlit-folium to send back what this function
        # actually reads (clicks and drawn shapes). Including zoom/center
        # here would make every mouse-wheel scroll also count as "new
        # state" and trigger a full script rerun on every scroll tick -
        # which fights your in-progress zoom gesture instead of just
        # reacting to real clicks and drawings.
        returned_objects=["last_clicked", "last_active_drawing"],
    )

    current_clicked = (output or {}).get("last_clicked")
    # Only the FIRST click (while no launch point is set yet) sets it.
    # Once set, further clicks are left alone - that's what lets the Draw
    # tool's own vertex clicks (which also show up as "last_clicked") be
    # used freely afterward to draw the inspection area.
    if launch_point is None and is_new_click(current_clicked, st.session_state["prev_last_clicked"]):
        new_launch_point = extract_home_point(output)
        if new_launch_point:
            st.session_state["launch_point"] = new_launch_point
            st.session_state["prev_last_clicked"] = current_clicked
            # Without this, the map above would already have been drawn
            # using the OLD launch point (from before this click) by the
            # time we learn about the new one - the green marker would
            # only appear on some LATER, unrelated rerun. Rerunning
            # immediately redraws the map right now, using the point we
            # just saved, so it appears on this very click.
            st.rerun()

    st.session_state["prev_last_clicked"] = current_clicked


    drawn_latlon = extract_polygon_points(output)

    return drawn_latlon, st.session_state["launch_point"]

