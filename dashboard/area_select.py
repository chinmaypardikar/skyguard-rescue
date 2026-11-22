"""
Week 7 Step E2: interactive map with a drawing tool for selecting an
inspection area.

extract_polygon_points() is pure data parsing - no map library, no
Streamlit - so it is tested the same way as every other module.

render_area_selector() actually draws the interactive map (folium +
streamlit-folium) and uses extract_polygon_points() on its output. This
part needs a running Streamlit session and a map library to execute, so
it is exercised by running the dashboard rather than by a unit test.
"""

import folium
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


def render_area_selector(home_lat, home_lon, zoom_start=17):
    """
    Render an interactive map centered on the home point, with a drawing
    tool for polygons and rectangles (Leaflet.draw, via folium).

    Returns the most recently drawn shape as a list of (lat, lon) tuples
    (see extract_polygon_points()), or None if nothing has been drawn.
    """
    m = folium.Map(location=[home_lat, home_lon], zoom_start=zoom_start)
    folium.Marker(
        [home_lat, home_lon], tooltip="Home / safe landing point",
        icon=folium.Icon(color="green", icon="home"),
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

    output = st_folium(m, width=None, height=500, use_container_width=True, key="area_selector_map")

    return extract_polygon_points(output)
