"""Saving and loading the timetable and settings as JSON."""

import json
import os

from models import Timetable

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timetable.json")


def load(path=DATA_FILE):
    """Return (timetable, settings). Starts fresh if the file is missing or broken."""
    if not os.path.exists(path):
        return Timetable(), {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Timetable.from_dict(data.get("timetable", {})), data.get("settings", {})
    except (json.JSONDecodeError, OSError, TypeError, KeyError):
        return Timetable(), {}


def save(timetable, settings, path=DATA_FILE):
    data = {"timetable": timetable.to_dict(), "settings": settings}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)  # write-then-rename, so a crash can't corrupt the file
