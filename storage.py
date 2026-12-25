"""Persistent configuration and game preset storage."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from roblox_api import DEFAULT_PLACE_ID

MAX_HISTORY_SIZE = 300

DEFAULT_PRESETS: list[dict[str, str]] = [
    {"name": "Catch a Monster", "place_id": DEFAULT_PLACE_ID},
]

DEFAULT_CONFIG: dict[str, Any] = {
    "place_id": DEFAULT_PLACE_ID,
    "mode": "lowest",  # "lowest" | "random" | "range"
    "min_players": 1,
    "max_players": 5,
    "fetch_limit": 10,  # 10 | 25 | 50 | 100
    "interval_value": 60,
    "interval_unit": "Seconds",  # "Seconds" | "Minutes"
    "auto_close_roblox": True,
    "visited_servers": [],
    "game_presets": list(DEFAULT_PRESETS),
}


def get_app_dir() -> Path:
    """Return the directory containing the script or compiled executable."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_config_path() -> Path:
    return get_app_dir() / "hopper_config.json"


def load_config() -> dict[str, Any]:
    """Load saved settings from hopper_config.json, falling back to defaults."""
    config = dict(DEFAULT_CONFIG)
    path = get_config_path()
    if not path.exists():
        return config

    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            config.update(data)
    except (OSError, json.JSONDecodeError):
        pass

    if not isinstance(config.get("visited_servers"), list):
        config["visited_servers"] = []

    # Normalize legacy unit labels if any
    unit = config.get("interval_unit", "Seconds")
    if unit == "Detik":
        config["interval_unit"] = "Seconds"
    elif unit == "Menit":
        config["interval_unit"] = "Minutes"
    elif unit not in ("Seconds", "Minutes"):
        config["interval_unit"] = "Seconds"

    raw_presets = config.get("game_presets")
    valid_presets: list[dict[str, str]] = []
    if isinstance(raw_presets, list):
        for item in raw_presets:
            if (
                isinstance(item, dict)
                and isinstance(item.get("name"), str)
                and isinstance(item.get("place_id"), str)
                and item["name"].strip()
                and item["place_id"].strip().isdigit()
            ):
                valid_presets.append(
                    {
                        "name": item["name"].strip(),
                        "place_id": item["place_id"].strip(),
                    }
                )
    config["game_presets"] = valid_presets if valid_presets else list(DEFAULT_PRESETS)

    return config


def save_config(config: dict[str, Any]) -> None:
    """Persist settings and presets to hopper_config.json."""
    to_save = dict(config)
    visited = to_save.get("visited_servers", [])
    if isinstance(visited, list) and len(visited) > MAX_HISTORY_SIZE:
        to_save["visited_servers"] = visited[-MAX_HISTORY_SIZE:]

    path = get_config_path()
    try:
        with path.open("w", encoding="utf-8") as f:
            json.dump(to_save, f, indent=2, ensure_ascii=False)
    except OSError:
        pass
