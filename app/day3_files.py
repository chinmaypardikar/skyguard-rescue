"""Day 3: saving and loading data as JSON files with pathlib.

LEARNING EXAMPLE with SIMULATED numbers.
"""

import json
from pathlib import Path

from app.day3_wind_stats import summarise_wind

# Project folder = two levels above this file. Works on Mac, Windows and Linux.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def save_json(data, path):
    """Write a dictionary or list to a JSON file, creating the folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_json(path):
    """Read a JSON file and return its content. Gives a clear error if missing."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    sample_path = DATA_DIR / "day3_sample_wind.json"

    # Everything saved here is labelled as simulated.
    sample = {
        "data_source": "SIMULATED",
        "wind_speeds_ms": [3.2, 4.1, 5.0, 6.8, 7.5, 9.1, 8.4, 5.9],
    }

    save_json(sample, sample_path)
    print(f"Saved file: {sample_path}")

    loaded = load_json(sample_path)
    print(f"Data source label : {loaded['data_source']}")
    print(f"Loaded wind speeds: {loaded['wind_speeds_ms']}")

    result = summarise_wind(loaded["wind_speeds_ms"])
    print(f"Average after loading: {result['average']:.2f} m/s")
