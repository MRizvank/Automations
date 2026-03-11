import json
import os

BASE_PATH = "memory"
DAILY_FILE = os.path.join(BASE_PATH, "daily.json")


def _ensure_memory_file():
    """Ensure memory folder and file exist properly."""
    if not os.path.exists(BASE_PATH):
        os.makedirs(BASE_PATH)

    if not os.path.exists(DAILY_FILE):
        with open(DAILY_FILE, "w") as f:
            json.dump([], f)


def load_daily():
    _ensure_memory_file()

    try:
        with open(DAILY_FILE, "r") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except Exception:
        return []


def save_daily(entry):
    _ensure_memory_file()

    data = load_daily()
    data.append(entry)

    with open(DAILY_FILE, "w") as f:
        json.dump(data, f, indent=2)