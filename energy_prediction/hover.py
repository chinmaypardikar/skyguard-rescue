"""Hover power from physics (momentum theory) and a way to calibrate it from a real hover.

To hover, the rotors must push air downwards with a force equal to the drone's weight.
Momentum theory gives the IDEAL power needed for that. One overall efficiency number covers
everything that is not ideal (propeller, motor, speed controller, drag).

The drone settings in config/settings.json are ASSUMED placeholders. The efficiency is the
most uncertain one: calibrate it with a real hover test (see efficiency_from_hover_measurement).
"""

import math

GRAVITY_MS2 = 9.81
GAS_CONSTANT_AIR = 287.05          # J / (kg K), for dry air
STANDARD_PRESSURE_PA = 101325.0    # ASSUMED sea-level pressure; real pressure changes with weather
STANDARD_DENSITY = 1.225           # kg/m3 at 15 degrees C, sea level


def air_density_kg_m3(temperature_c, pressure_pa=STANDARD_PRESSURE_PA):
    """Air density from temperature (ideal gas law). Colder air is denser."""
    if temperature_c < -50 or temperature_c > 60:
        raise ValueError(f"Temperature {temperature_c} C is outside the range this model is meant for")
    if pressure_pa <= 0:
        raise ValueError(f"Pressure must be above zero, got {pressure_pa}")
    return pressure_pa / (GAS_CONSTANT_AIR * (temperature_c + 273.15))


def rotor_disk_area_m2(rotors, prop_diameter_m):
    """Total area swept by all propellers."""
    if rotors < 1 or int(rotors) != rotors:
        raise ValueError(f"Number of rotors must be a whole number of at least 1, got {rotors}")
    if prop_diameter_m <= 0:
        raise ValueError(f"Propeller diameter must be above zero, got {prop_diameter_m}")
    return rotors * math.pi * (prop_diameter_m / 2) ** 2


def ideal_hover_power_w(mass_kg, disk_area_m2, air_density=STANDARD_DENSITY):
    """Ideal power to hover: P = T^1.5 / sqrt(2 x density x area), with thrust T = weight."""
    if mass_kg <= 0:
        raise ValueError(f"Mass must be above zero, got {mass_kg}")
    if disk_area_m2 <= 0 or air_density <= 0:
        raise ValueError("Disk area and air density must be above zero")
    thrust_n = mass_kg * GRAVITY_MS2
    return thrust_n ** 1.5 / math.sqrt(2 * air_density * disk_area_m2)


def hover_power_w(drone, air_density=STANDARD_DENSITY):
    """Electrical power (W) the battery must deliver to hover."""
    efficiency = drone["hover_efficiency"]
    if efficiency <= 0 or efficiency > 1:
        raise ValueError(f"Hover efficiency must be above 0 and at most 1, got {efficiency}")
    area = rotor_disk_area_m2(drone["rotors"], drone["prop_diameter_m"])
    return ideal_hover_power_w(drone["mass_kg"], area, air_density) / efficiency


def efficiency_from_hover_measurement(drone, voltage_v, current_a, air_density=STANDARD_DENSITY):
    """Efficiency implied by a REAL hover: ideal power divided by measured electrical power."""
    if voltage_v <= 0 or current_a <= 0:
        raise ValueError("Voltage and current must be above zero")
    area = rotor_disk_area_m2(drone["rotors"], drone["prop_diameter_m"])
    ideal = ideal_hover_power_w(drone["mass_kg"], area, air_density)
    efficiency = ideal / (voltage_v * current_a)
    if efficiency > 1:
        raise ValueError(
            f"Efficiency {efficiency:.2f} is above 1, which is physically impossible. "
            "Check the mass, propeller size and the measured voltage and current."
        )
    return efficiency


def hover_endurance_min(power_w, energy_wh):
    """Minutes of pure hovering the given energy would last (an upper bound, not a mission time)."""
    if power_w <= 0 or energy_wh < 0:
        raise ValueError("Power must be above zero and energy cannot be negative")
    return energy_wh / power_w * 60


if __name__ == "__main__":
    from app.config import load_settings
    from energy_prediction.battery import usable_energy_wh

    settings = load_settings()
    drone = settings["drone"]
    usable = usable_energy_wh(settings["battery"])
    nominal_voltage = settings["battery"]["cells"] * settings["battery"]["nominal_cell_voltage_v"]

    area = rotor_disk_area_m2(drone["rotors"], drone["prop_diameter_m"])
    ideal = ideal_hover_power_w(drone["mass_kg"], area)
    power = hover_power_w(drone)

    print("DRONE (ASSUMED placeholder values from config/settings.json)")
    print(f"  Mass {drone['mass_kg']} kg, {drone['rotors']} rotors, propeller {drone['prop_diameter_m'] * 1000:.0f} mm")
    print(f"  Rotor disk area       : {area:.3f} m2")
    print(f"  Ideal hover power     : {ideal:.1f} W")
    print(f"  Hover efficiency      : {drone['hover_efficiency']} (ASSUMED)")
    print(f"  Electrical hover power: {power:.1f} W  (about {power / nominal_voltage:.1f} A at {nominal_voltage:.1f} V)")
    print(f"  Hover-only endurance  : {hover_endurance_min(power, usable):.1f} min on {usable:.1f} Wh (upper bound)")

    print()
    print("EFFECT OF AIR TEMPERATURE (cold air is denser, so hovering needs less power)")
    for temperature in [0, 15, 30]:
        density = air_density_kg_m3(temperature)
        print(f"  {temperature:>2} C: density {density:.3f} kg/m3 -> hover power {hover_power_w(drone, density):.1f} W")

    print()
    print("EFFECT OF MASS (a heavier drone needs more power than its weight difference suggests)")
    for mass in [1.2, 1.4, 1.6]:
        heavier = dict(drone, mass_kg=mass)
        print(f"  {mass:.1f} kg -> hover power {hover_power_w(heavier):.1f} W")

    print()
    print("CALIBRATION EXAMPLE (SIMULATED hover measurement: 15.4 V, 12.5 A)")
    measured = efficiency_from_hover_measurement(drone, 15.4, 12.5)
    print(f"  Efficiency implied by this hover: {measured:.2f}  (placeholder was {drone['hover_efficiency']})")
