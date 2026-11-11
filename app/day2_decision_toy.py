"""Day 2 toy program: a simple fixed-threshold battery rule.

This is a LEARNING EXAMPLE, not real flight logic.
It will later become our 'fixed battery-threshold return-to-home' baseline.
"""

# Variables: named boxes that hold values.
battery_percent = 29
return_home_threshold = 30   # below this, the drone should return home
warning_threshold = 50       # below this, we only warn the pilot

print(f"Battery level: {battery_percent}%")

# Decision: Python checks these rules from top to bottom.
if battery_percent > warning_threshold:
    decision = "CONTINUE MISSION"
elif battery_percent > return_home_threshold:
    decision = "CONTINUE MISSION, BUT WATCH THE BATTERY"
else:
    decision = "RETURN HOME"

print(f"Decision: {decision}")
