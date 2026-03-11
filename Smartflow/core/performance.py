# core/performance.py

import json
import os

PERFORMANCE_FILE = "data/performance.json"


def save_daily_performance(entry):

    # Ensure file exists
    if not os.path.exists(PERFORMANCE_FILE):
        with open(PERFORMANCE_FILE, "w") as f:
            json.dump([], f)

    # Load existing data
    with open(PERFORMANCE_FILE, "r") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            data = []

    # Ensure it's a list
    if not isinstance(data, list):
        data = []

    # Append entry
    data.append(entry)

    # Save back
    with open(PERFORMANCE_FILE, "w") as f:
        json.dump(data, f, indent=4)


def load_daily():
    """
    Load all stored performance entries.
    """
    if not os.path.exists(PERFORMANCE_FILE):
        return []

    with open(PERFORMANCE_FILE, "r") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return []

    if not isinstance(data, list):
        return []

    return data