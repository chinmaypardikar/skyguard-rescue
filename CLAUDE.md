# CLAUDE.md - SKYGUARD RESCUE project memory

## Project
Python research prototype: weather/wind, energy prediction, camera perception,
risk assessment, recovery decision engine, Streamlit dashboard.
Decisions: CONTINUE, REROUTE, RETURN HOME, ALTERNATIVE RECOVERY LOCATION, REQUEST HUMAN.

## Rules
- The AI only advises. It never controls motors or bypasses safety constraints.
- Mandatory safety rules override any favourable risk score.
- Never connect to or arm a real drone without explicit permission.
- Label simulated data clearly. Never present simulated results as real measurements.
- Use pathlib for paths. Keep configuration separate from code. Write tests.
- User is a beginner: explain in simple English, one step at a time, wait for confirmation.

## Setup
- Mac: Apple Silicon, Python 3.12.12 from Homebrew, virtual environment in .venv
- Do not use the conda base Python (3.14) for this project.

## Progress
- Week 1 Day 1: environment checked, .venv created, folder structure created, Git started.
- Week 1 Day 1 complete: venv, folder structure, Git, requirements.txt, first pytest passing.
- Week 1 Day 2 complete: variables, functions, dictionaries, fixed-threshold baseline, first status-based decision with reasons, 11 tests passing.
- Week 1 Day 3 complete: lists and loops (wind statistics), JSON files with pathlib, config/settings.json with validation, 21 tests passing.
- Week 1 Day 4 complete: mission planner (polygon tools, camera line spacing, lawnmower waypoints, plan_mission(), mission settings in config), 59 tests passing.
- Week 2 Step A complete: Open-Meteo download, checked hourly parser, offline-saved forecast, 66 tests passing.
- Week 2 Step B complete: wind at flight height (vector blend of 10 m and 80 m), headwind/crosswind per route leg, offline demo from saved forecast, 81 tests passing.
- Week 2 Step C complete: flight window from forecast hours, worst-hour planning wind with ASSUMED forecast-error margin, wind-limit flags, 93 tests passing.
- Week 2 Step D complete: get_forecast() with live download, saved fallback, data-age check and location check, weather settings in config, 104 tests passing.
