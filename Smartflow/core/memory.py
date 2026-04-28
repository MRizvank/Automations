import os
import json
import threading
from datetime import datetime
from core.logger import log

MEMORY_DIR = "data"

if not os.path.exists(MEMORY_DIR):
    os.makedirs(MEMORY_DIR)

# In-memory LRU cache for chat history — avoids disk reads on every message
_memory_cache = {}  # chat_id -> data dict
_memory_lock = threading.Lock()
_memory_dirty = set()  # chat_ids that need flushing


def _get_user_file(chat_id):
    return os.path.join(MEMORY_DIR, f"{chat_id}.json")


def _load_user_data(chat_id):
    """Load user data from disk, with in-memory cache."""
    with _memory_lock:
        if str(chat_id) in _memory_cache:
            return _memory_cache[str(chat_id)]
    
    file_path = _get_user_file(chat_id)
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {}
    else:
        data = {}
    
    with _memory_lock:
        _memory_cache[str(chat_id)] = data
    
    return data


def _flush_user_data(chat_id):
    """Write user data to disk."""
    with _memory_lock:
        data = _memory_cache.get(str(chat_id))
        if data is None:
            return
        snapshot = data.copy()
    
    file_path = _get_user_file(chat_id)
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2)
    except Exception as e:
        log(f"⚠️ Memory flush error for {chat_id}: {e}")


def save_message(chat_id, role, content):
    """Save a chat message with in-memory buffering and periodic flush."""
    today = datetime.now().strftime("%Y-%m-%d")
    
    data = _load_user_data(chat_id)

    if today not in data:
        data[today] = []

    data[today].append({
        "timestamp": datetime.now().isoformat(),
        "role": role,
        "content": content
    })

    # Removed truncation to save "each and every conversation" for future reference.
    # The full history is now preserved on disk.

    with _memory_lock:
        _memory_cache[str(chat_id)] = data
        _memory_dirty.add(str(chat_id))
    
    # Flush to disk every 5 messages per chat, OR immediately for assistant responses
    if len(data[today]) % 5 == 0 or role == "assistant":
        _flush_user_data(chat_id)


def load_chat_history(chat_id, limit=25):
    """Load recent conversation across multiple days (from memory cache)."""
    data = _load_user_data(chat_id)
    
    if not data:
        return []

    all_messages = []

    # Sort dates newest first and collect messages until limit is reached
    for date in sorted(data.keys(), reverse=True):
        if date == "settings":
            continue
        day_messages = data[date]
        all_messages = day_messages + all_messages
        if len(all_messages) >= limit:
            break

    # Return exactly the last N messages requested
    return all_messages[-limit:]


def get_user_settings(chat_id):
    """Load user-specific settings (model, agent mode, etc.)."""
    data = _load_user_data(chat_id)
    return data.get("settings", {})


def save_user_settings(chat_id, settings):
    """Save user-specific settings."""
    data = _load_user_data(chat_id)
    
    if "settings" not in data:
        data["settings"] = {}
        
    data["settings"].update(settings)
    
    with _memory_lock:
        _memory_cache[str(chat_id)] = data
    
    # Settings changes flush immediately
    _flush_user_data(chat_id)


def _background_memory_flusher():
    """Background worker to flush dirty memory caches to disk."""
    while True:
        import time
        time.sleep(15)  # Flush every 15 seconds
        
        with _memory_lock:
            dirty_ids = list(_memory_dirty)
            _memory_dirty.clear()
        
        for cid in dirty_ids:
            _flush_user_data(cid)


# Start background flusher
threading.Thread(target=_background_memory_flusher, daemon=True).start()