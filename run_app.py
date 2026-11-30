"""
Entry point for the packaged SKYGUARD RESCUE desktop app.

When bundled with PyInstaller into a standalone macOS .app (and later a
Windows .exe), double-clicking the app runs this script, which starts
the same Streamlit dashboard used during development (dashboard/app.py)
and opens it in the default web browser - no terminal, no manually
running `streamlit run`, no separate Python installation needed on the
end user's machine.
"""

import os
import sys
from pathlib import Path

# Force Streamlit into normal "production" mode (serves its own compiled
# frontend on the same port as the backend), not "development mode"
# (expects a separate frontend dev server on port 3000). Must be set
# before streamlit is imported.
os.environ["STREAMLIT_GLOBAL_DEVELOPMENT_MODE"] = "false"

base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
sys.path.insert(0, str(base_dir))

# Explicitly import every top-level project package the dashboard needs.
# dashboard/app.py itself is bundled as a raw data file (not scanned for
# imports), so PyInstaller never discovers its dependencies on its own.
# Importing each one here, as a real Python import statement, makes
# PyInstaller's analyzer trace and bundle each package's own code (and
# everything *it* imports) automatically. This also avoids a name
# collision between the real "app" package and dashboard/app.py itself
# (our dashboard script's filename), by caching "app" correctly first.
import app.config  # noqa: F401
import energy_prediction.feasibility  # noqa: F401
import mission_planning.planner  # noqa: F401
import recovery.decision_engine  # noqa: F401
import risk_assessment.mission_risk  # noqa: F401
import weather.flight_window  # noqa: F401
import weather.open_meteo  # noqa: F401
import weather.service  # noqa: F401

from streamlit.web import cli as stcli


def main():
    app_path = base_dir / "dashboard" / "app.py"

    sys.argv = [
        "streamlit",
        "run",
        str(app_path),
        "--server.headless=false",
        "--browser.gatherUsageStats=false",
    ]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()

