"""
Week 7 Step E1: convert between real-world latitude/longitude and this
project's local coordinate system (metres, origin = home point, x = east,
y = north - see CLAUDE.md conventions).

Uses a simple equirectangular (flat-earth) approximation, which is
accurate to well under 1% error for small areas like a single inspection
site (a few hundred metres to a few km across). This is NOT accurate
for large distances or near the poles - fine for this project's scope.
"""

import math

EARTH_RADIUS_M = 6371000.0  # ASSUMED: mean Earth radius, standard approximation


def latlon_to_local_xy(lat_deg, lon_deg, home_lat_deg, home_lon_deg):
    """
    Convert a (latitude, longitude) point to local (x, y) metres relative
    to a home point, using a flat-earth approximation.

    x = east (positive), y = north (positive), matching this project's
    local-coordinate convention (CLAUDE.md).
    """
    lat_rad = math.radians(home_lat_deg)
    dlat = math.radians(lat_deg - home_lat_deg)
    dlon = math.radians(lon_deg - home_lon_deg)

    y = dlat * EARTH_RADIUS_M
    x = dlon * EARTH_RADIUS_M * math.cos(lat_rad)
    return x, y


def local_xy_to_latlon(x_m, y_m, home_lat_deg, home_lon_deg):
    """
    Convert a local (x, y) metres point back to (latitude, longitude),
    the inverse of latlon_to_local_xy(). Same flat-earth approximation.
    """
    lat_rad = math.radians(home_lat_deg)
    dlat = y_m / EARTH_RADIUS_M
    dlon = x_m / (EARTH_RADIUS_M * math.cos(lat_rad))

    lat_deg = home_lat_deg + math.degrees(dlat)
    lon_deg = home_lon_deg + math.degrees(dlon)
    return lat_deg, lon_deg


def polygon_latlon_to_local(points_latlon, home_lat_deg, home_lon_deg):
    """
    Convert a list of (lat, lon) points (e.g. a drawn area on a map) into
    a list of local (x, y) metre points, in the same order.
    """
    return [
        latlon_to_local_xy(lat, lon, home_lat_deg, home_lon_deg)
        for lat, lon in points_latlon
    ]


def bounding_box_span_m(points_xy):
    """
    Return (width_m, height_m): the size of the smallest axis-aligned box
    that contains all of these local-metre (x, y) points.

    Used to sanity-check a drawn area's real-world size before planning a
    mission for it - a shape drawn while zoomed far out on a map can look
    small on screen but actually span many kilometres.
    """
    if not points_xy:
        raise ValueError("Need at least one point to compute a bounding box")
    xs = [p[0] for p in points_xy]
    ys = [p[1] for p in points_xy]
    return max(xs) - min(xs), max(ys) - min(ys)


def polygon_centroid_latlon(points_latlon):
    """
    Return a single representative (lat, lon) point for a drawn area: the
    plain average of its corner points (NOT the true area-weighted centroid
    of the polygon shape, just the average of the corners - a reasonable
    approximation for picking "roughly where is this area" for a weather
    lookup, given how small these inspection areas are).
    """
    if not points_latlon:
        raise ValueError("Need at least one point to compute a centroid")
    lats = [lat for lat, lon in points_latlon]
    lons = [lon for lat, lon in points_latlon]
    return sum(lats) / len(lats), sum(lons) / len(lons)


if __name__ == "__main__":
    # ASSUMED example home point (same as settings.json's example site,
    # for demo purposes).
    home_lat, home_lon = 52.5200, 13.4050  # Berlin, as an example

    # ASSUMED example drawn point, roughly 100 m east and 50 m north of home.
    test_lat, test_lon = 52.5205, 13.4064

    x, y = latlon_to_local_xy(test_lat, test_lon, home_lat, home_lon)
    print(f"({test_lat}, {test_lon}) -> local ({x:.1f} m east, {y:.1f} m north)")

    back_lat, back_lon = local_xy_to_latlon(x, y, home_lat, home_lon)
    print(f"local ({x:.1f}, {y:.1f}) -> back to ({back_lat:.6f}, {back_lon:.6f})")
    print(f"round-trip error: lat {abs(back_lat - test_lat):.8f} deg, lon {abs(back_lon - test_lon):.8f} deg")
