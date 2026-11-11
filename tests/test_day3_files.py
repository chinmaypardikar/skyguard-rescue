"""Tests for saving and loading JSON files."""

import pytest

from app.day3_files import load_json, save_json


def test_save_then_load_gives_same_data(tmp_path):
    # tmp_path is a temporary folder that pytest creates and cleans up for us.
    data = {"data_source": "SIMULATED", "wind_speeds_ms": [1.5, 2.5]}
    file_path = tmp_path / "sub_folder" / "test.json"

    save_json(data, file_path)

    assert load_json(file_path) == data


def test_loading_missing_file_gives_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_json(tmp_path / "does_not_exist.json")
