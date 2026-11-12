"""Tests for hover power (momentum theory)."""

import pytest

from energy_prediction.hover import (
    air_density_kg_m3,
    efficiency_from_hover_measurement,
    hover_endurance_min,
    hover_power_w,
    ideal_hover_power_w,
    rotor_disk_area_m2,
)
from tests.test_config import valid_settings


def drone():
    return valid_settings()["drone"]


def test_air_density_at_15_degrees_is_the_standard_value():
    assert air_density_kg_m3(15) == pytest.approx(1.225, abs=0.001)


def test_cold_air_is_denser_than_warm_air():
    assert air_density_kg_m3(0) > air_density_kg_m3(30)


def test_rotor_disk_area():
    assert rotor_disk_area_m2(4, 0.254) == pytest.approx(0.2027, abs=0.0005)


def test_ideal_hover_power_of_the_placeholder_drone():
    area = rotor_disk_area_m2(4, 0.254)
    assert ideal_hover_power_w(1.4, area) == pytest.approx(72.2, abs=0.2)


def test_electrical_hover_power_includes_the_efficiency():
    assert hover_power_w(drone()) == pytest.approx(160.5, abs=0.3)


def test_doubling_the_rotor_area_cuts_ideal_power_by_square_root_of_two():
    area = rotor_disk_area_m2(4, 0.254)
    ratio = ideal_hover_power_w(1.4, 2 * area) / ideal_hover_power_w(1.4, area)
    assert ratio == pytest.approx(1 / 2 ** 0.5)


def test_doubling_the_mass_multiplies_power_by_two_to_the_power_1_5():
    area = rotor_disk_area_m2(4, 0.254)
    ratio = ideal_hover_power_w(2.8, area) / ideal_hover_power_w(1.4, area)
    assert ratio == pytest.approx(2 ** 1.5)


def test_denser_air_needs_less_power():
    assert hover_power_w(drone(), air_density_kg_m3(0)) < hover_power_w(drone(), air_density_kg_m3(30))


def test_calibration_recovers_the_efficiency_used_to_make_the_power():
    power = hover_power_w(drone())
    current = power / 14.8
    assert efficiency_from_hover_measurement(drone(), 14.8, current) == pytest.approx(0.45)


def test_impossible_measurement_is_rejected():
    # 14.8 W is far below the physical minimum for this drone, so efficiency would be above 1.
    with pytest.raises(ValueError):
        efficiency_from_hover_measurement(drone(), 14.8, 1.0)


def test_hover_endurance():
    assert hover_endurance_min(120, 60) == pytest.approx(30.0)


def test_efficiency_of_exactly_one_is_allowed_but_not_above():
    settings = drone()
    settings["hover_efficiency"] = 1.0
    assert hover_power_w(settings) == pytest.approx(72.2, abs=0.2)
    settings["hover_efficiency"] = 1.2
    with pytest.raises(ValueError):
        hover_power_w(settings)
    settings["hover_efficiency"] = 0
    with pytest.raises(ValueError):
        hover_power_w(settings)


def test_impossible_drone_values_are_rejected():
    with pytest.raises(ValueError):
        rotor_disk_area_m2(0, 0.254)
    with pytest.raises(ValueError):
        rotor_disk_area_m2(2.5, 0.254)
    with pytest.raises(ValueError):
        rotor_disk_area_m2(4, 0)
    with pytest.raises(ValueError):
        ideal_hover_power_w(0, 0.2)


def test_impossible_air_values_are_rejected():
    with pytest.raises(ValueError):
        air_density_kg_m3(-80)
    with pytest.raises(ValueError):
        air_density_kg_m3(100)
    with pytest.raises(ValueError):
        air_density_kg_m3(15, pressure_pa=0)


def test_impossible_endurance_inputs_are_rejected():
    with pytest.raises(ValueError):
        hover_endurance_min(0, 60)
    with pytest.raises(ValueError):
        hover_endurance_min(120, -1)
