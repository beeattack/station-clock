"""Settings data model and JSON persistence for Station Clock.

This module is import-safe: it has no tkinter dependency and no side effects
at import time.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path


CONFIG_PATH = Path(os.environ.get("APPDATA", str(Path.home()))) / "StationClock" / "config.json"


@dataclass
class Settings:
    size: str = "medium"
    timezone: str = "UTC"
    bg_color: str = "#010203"
    face_color: str = "#FFFFFF"
    border_color: str = "#000000"
    hour_hand_color: str = "#000000"
    minute_hand_color: str = "#000000"
    second_hand_color: str = "#FF0000"
    tick_color: str = "#000000"
    numeral_color: str = "#000000"
    opacity: float = 1.0
    auto_start: bool = False
    always_on_top: bool = True
    alarm_enabled: bool = False
    alarm_interval_minutes: int = 15
    alarm_type: str = "flash"  # "flash", "sound", or "both"
    alarm_flash_color: str = "#FF3B30"


def load(path: Path = CONFIG_PATH) -> Settings:
    """Load settings from JSON file; return defaults if missing or unreadable."""
    if not path.exists():
        return Settings()
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return Settings()

    known = {f.name for f in fields(Settings)}
    filtered = {k: v for k, v in data.items() if k in known}
    return Settings(**filtered)


def save(settings: Settings, path: Path = CONFIG_PATH) -> None:
    """Serialize settings to JSON, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(asdict(settings), f, indent=2)
