import os
import json
from datetime import datetime
from core.logger import log

MEMORY_DIR = "data"

if not os.path.exists(MEMORY_DIR):
    os.makedirs(MEMORY_DIR)


def _get_user_file(chat_id):
    return os.path.join(MEMORY_DIR, f"{chat_id}.json")


def save_message(chat_id, role, content):
    today = datetime.now().strftime("%Y-%m-%d")
    file_path = _get_user_file(chat_id)

    # Load existing memory
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {}
    else:
        data = {}

    if today not in data:
        data[today] = []

    data[today].append({
        "timestamp": datetime.now().isoformat(),
        "role": role,
        "content": content
    })

    # Limit per day memory (avoid file explosion)
    data[today] = data[today][-50:]

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_chat_history(chat_id, limit=15):
    """
    Load recent conversation across multiple days.
    """

    file_path = _get_user_file(chat_id)

    if not os.path.exists(file_path):
        return []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except:
        return []

    all_messages = []

    # Sort dates newest first
    for date in sorted(data.keys(), reverse=True):
        if date == "settings":
            continue
        all_messages.extend(data[date])

    # Return last N messages
    return all_messages[-limit:]


def get_user_settings(chat_id):
    """
    Load user-specific settings (model, agent mode, etc.).
    """
    file_path = _get_user_file(chat_id)
    if not os.path.exists(file_path):
        return {}
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("settings", {})
    except:
        return {}


def save_user_settings(chat_id, settings):
    """
    Save user-specific settings.
    """
    file_path = _get_user_file(chat_id)
    
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {}
    else:
        data = {}
    
    if "settings" not in data:
        data["settings"] = {}
        
    data["settings"].update(settings)
    
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)