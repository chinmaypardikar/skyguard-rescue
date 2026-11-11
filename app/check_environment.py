"""Day 1 check: confirms Python, the operating system and NumPy work together."""

import platform
import sys
from pathlib import Path

import numpy as np


def main():
    # Path(__file__) is this file's location. .parent.parent goes up two levels
    # to the project folder. pathlib works the same on Mac, Windows and Linux.
    project_root = Path(__file__).resolve().parent.parent

    print("SKYGUARD RESCUE - environment check")
    print(f"Python version   : {sys.version.split()[0]}")
    print(f"Operating system : {platform.system()} ({platform.machine()})")
    print(f"NumPy version    : {np.__version__}")
    print(f"Project folder   : {project_root}")

    numbers = np.array([1, 2, 3])
    print(f"NumPy test       : sum of [1, 2, 3] = {numbers.sum()}")


if __name__ == "__main__":
    main()
