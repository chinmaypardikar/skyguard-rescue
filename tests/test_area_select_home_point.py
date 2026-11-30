from dashboard.area_select import extract_home_point


def test_extract_home_point_none_when_no_output():
    assert extract_home_point(None) is None


def test_extract_home_point_none_when_nothing_clicked():
    assert extract_home_point({}) is None
    assert extract_home_point({"last_clicked": None}) is None


def test_extract_home_point_returns_lat_lon_tuple():
    result = extract_home_point({"last_clicked": {"lat": 51.5, "lng": 10.5}})
    assert result == (51.5, 10.5)


def test_extract_home_point_none_when_lng_missing():
    assert extract_home_point({"last_clicked": {"lat": 51.5}}) is None


def test_extract_home_point_normalizes_unwrapped_longitude():
    result = extract_home_point({"last_clicked": {"lat": 51.5, "lng": 190.0}})
    assert result == (51.5, -170.0)
