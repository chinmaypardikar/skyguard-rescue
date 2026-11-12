"""Battery maths: energy in Wh, usable energy, reserve, and energy used from voltage x current x time.

All battery numbers in config/settings.json are ASSUMED placeholders until the real battery
is chosen. Read the real values from the battery label (for example '5000mAh 4S 14.8V').
"""


def total_energy_wh(capacity_mah, cells, nominal_cell_voltage_v):
    """Nominal energy stored in the battery, in watt-hours (Wh)."""
    if capacity_mah <= 0:
        raise ValueError(f"Battery capacity must be above zero, got {capacity_mah}")
    if cells < 1 or int(cells) != cells:
        raise ValueError(f"Number of cells must be a whole number of at least 1, got {cells}")
    if nominal_cell_voltage_v <= 0:
        raise ValueError(f"Nominal cell voltage must be above zero, got {nominal_cell_voltage_v}")
    return (capacity_mah / 1000) * cells * nominal_cell_voltage_v


def usable_energy_wh(battery_settings):
    """Energy we may really count on: nominal energy times the health factor (ageing, cold, load)."""
    health = battery_settings["health_factor"]
    if health <= 0 or health > 1:
        raise ValueError(f"Health factor must be above 0 and at most 1, got {health}")
    total = total_energy_wh(
        battery_settings["capacity_mah"],
        battery_settings["cells"],
        battery_settings["nominal_cell_voltage_v"],
    )
    return total * health


def reserve_energy_wh(battery_settings):
    """Energy we never plan to use: the reserve percentage of the usable energy."""
    reserve = battery_settings["reserve_percent"]
    if reserve < 0 or reserve >= 100:
        raise ValueError(f"Reserve must be from 0 up to (not including) 100 percent, got {reserve}")
    return usable_energy_wh(battery_settings) * reserve / 100


def energy_to_percent(energy_wh, battery_settings):
    """Express an amount of energy as a percentage of the usable battery energy."""
    return energy_wh / usable_energy_wh(battery_settings) * 100


def energy_used_wh(voltage_v, current_a, time_s):
    """Energy used while drawing a steady current at a steady voltage: E = V x I x t."""
    if voltage_v < 0 or current_a < 0 or time_s < 0:
        raise ValueError("Voltage, current and time cannot be negative")
    return voltage_v * current_a * time_s / 3600


def energy_from_log(samples):
    """Energy used according to a log of (time, voltage, current) samples, in Wh.

    Uses the trapezoid rule: between two samples the power is taken as the average of the two.
    This is how real flight logs will be turned into measured energy.
    """
    if len(samples) < 2:
        raise ValueError("A log needs at least 2 samples")

    total_wh = 0.0
    for i in range(len(samples) - 1):
        a, b = samples[i], samples[i + 1]
        dt = b["time_s"] - a["time_s"]
        if dt <= 0:
            raise ValueError("Log times must increase from one sample to the next")
        for sample in (a, b):
            if sample["voltage_v"] < 0 or sample["current_a"] < 0:
                raise ValueError("Voltage and current cannot be negative")
        power_a = a["voltage_v"] * a["current_a"]
        power_b = b["voltage_v"] * b["current_a"]
        total_wh += (power_a + power_b) / 2 * dt / 3600
    return total_wh


if __name__ == "__main__":
    from app.config import load_settings

    battery = load_settings()["battery"]
    nominal_voltage = battery["cells"] * battery["nominal_cell_voltage_v"]

    print("BATTERY (ASSUMED placeholder values from config/settings.json)")
    print(f"  Label           : {battery['capacity_mah']} mAh, {battery['cells']}S, {nominal_voltage:.1f} V nominal")
    print(f"  Nominal energy  : {total_energy_wh(battery['capacity_mah'], battery['cells'], battery['nominal_cell_voltage_v']):.1f} Wh")
    print(f"  Usable energy   : {usable_energy_wh(battery):.1f} Wh  (health factor {battery['health_factor']})")
    print(f"  Reserve         : {reserve_energy_wh(battery):.2f} Wh  ({battery['reserve_percent']}% of usable)")

    one_minute = energy_used_wh(nominal_voltage, 11.0, 60)
    print()
    print("EXAMPLE (SIMULATED): 11 A at nominal voltage for 60 s")
    print(f"  Energy used     : {one_minute:.2f} Wh = {energy_to_percent(one_minute, battery):.1f}% of usable battery")

    # SIMULATED log: voltage sags slightly as the battery empties.
    log = [
        {"time_s": 0,  "voltage_v": 16.2, "current_a": 12.0},
        {"time_s": 10, "voltage_v": 15.9, "current_a": 11.0},
        {"time_s": 20, "voltage_v": 15.8, "current_a": 11.0},
        {"time_s": 30, "voltage_v": 15.7, "current_a": 10.5},
        {"time_s": 40, "voltage_v": 15.6, "current_a": 10.5},
    ]
    logged = energy_from_log(log)
    print()
    print("EXAMPLE (SIMULATED log, 40 s)")
    print(f"  Energy used     : {logged:.3f} Wh = {energy_to_percent(logged, battery):.2f}% of usable battery")
