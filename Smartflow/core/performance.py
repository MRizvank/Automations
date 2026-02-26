import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BASE_PATH = os.path.join(BASE_DIR, "logs")
FILE_PATH = os.path.join(BASE_PATH, "daily.json")


def _ensure():
    if not os.path.exists(BASE_PATH):
        os.makedirs(BASE_PATH)

    if not os.path.exists(FILE_PATH):
        with open(FILE_PATH, "w") as f:
            json.dump([], f)


def save_daily_performance(entry):
    _ensure()

    with open(FILE_PATH, "r") as f:
        data = json.load(f)

    data.append(entry)

    with open(FILE_PATH, "w") as f:
        json.dump(data, f, indent=2)


def load_daily():
    _ensure()

    with open(FILE_PATH, "r") as f:
        return json.load(f)