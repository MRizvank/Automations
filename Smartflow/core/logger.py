import os
import sys
import json
import threading
from datetime import datetime

# Paths
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "recent.log")
FULL_LOG_FILE = os.path.join(LOG_DIR, "relay.log")

_last_msg = ""
_last_time = 0

# In-memory buffer for recent.log — avoids reading file on every log() call
_recent_buffer = []
_recent_lock = threading.Lock()
_RECENT_MAX = 50
_flush_counter = 0


def log(msg: str):
    """
    Optimized logger with:
      - Terminal deduplication (prevents spam within 0.8s)
      - In-memory recent log buffer (flushes every 10 calls instead of per-call file I/O)
      - Append-only full log and JSONL daily log
    """
    global _last_msg, _last_time, _flush_counter
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {msg}"
    
    # 0. Terminal Deduplication (Prevent identical logs within 0.8s)
    now = datetime.now().timestamp()
    if msg == _last_msg and (now - _last_time < 0.8):
        return
        
    _last_msg = msg
    _last_time = now
    
    # Avoid recursion if redirection is active
    out = sys.stdout
    if hasattr(out, 'original_stream'):
        out.original_stream.write(log_entry + "\n")
        out.original_stream.flush()
    else:
        print(log_entry, flush=True)
    
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        
        # 1. Append to full log (persistent history) — fast append-only
        with open(FULL_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
        
        # 2. Buffer recent.log in memory — flush periodically
        with _recent_lock:
            _recent_buffer.append(log_entry + "\n")
            if len(_recent_buffer) > _RECENT_MAX:
                _recent_buffer.pop(0)
        
        _flush_counter += 1
        
        # Immediate flush for critical messages (User/AI/System/Error)
        # 📩 = Message, 🧠/🤖 = AI, 🚀/🛑 = Status, ❌/⚠️ = Fault
        critical_icons = ["📩", "🧠", "🤖", "🚀", "🛑", "❌", "⚠️", "✅"]
        is_critical = any(icon in msg for icon in critical_icons)
        
        if is_critical or _flush_counter >= 10:
            _flush_counter = 0
            _flush_recent_log()
            
        # 3. Daily JSON log for structured queries (Append-only JSONL)
        daily_log_file = os.path.join(LOG_DIR, "logs_daily.jsonl")
        
        # Determine log level/type for JSON
        msg_lower = msg.lower()
        log_type = "info"
        if any(err in msg_lower for err in ["error", "failed", "exception"]) or "❌" in msg:
            log_type = "error"
        elif "⚠️" in msg:
            log_type = "warning"
        elif any(icon in msg for icon in ["🧠", "📩", "🤖"]):
            log_type = "agent"
            
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "type": log_type,
            "content": msg
        }
        
        with open(daily_log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_data) + "\n")
            
    except Exception as e:
        # Fallback to print if file logging fails to avoid recursion or silence
        print(f"CRITICAL: Failed to write to log file: {e}")


def _flush_recent_log():
    """Write the in-memory recent buffer to disk."""
    with _recent_lock:
        snapshot = list(_recent_buffer)
    
    try:
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.writelines(snapshot[-_RECENT_MAX:])
    except Exception:
        pass


def get_recent_logs(n=50):
    """Get the last N log entries from memory (fast, no file I/O)."""
    with _recent_lock:
        return list(_recent_buffer[-n:])


class LoggerStream:
    """Redirects stdout/stderr to the log function."""
    def __init__(self, original_stream, is_error=False):
        self.original_stream = original_stream
        self.is_error = is_error
        self.buffer = ""

    def write(self, data):
        if data:
            self.buffer += data
            if "\n" in self.buffer:
                lines = self.buffer.split("\n")
                for line in lines[:-1]:
                    if line.strip():
                        prefix = "❌ " if self.is_error else ""
                        log(f"{prefix}{line}")
                self.buffer = lines[-1]
        
    def flush(self):
        if self.buffer.strip():
            prefix = "❌ " if self.is_error else ""
            log(f"{prefix}{self.buffer}")
            self.buffer = ""
        self.original_stream.flush()


def setup_global_logging():
    """Hook into sys.stdout and sys.stderr to capture everything."""
    # Avoid recursion: route print() inside log() to the original stream
    out = sys.stdout
    err = sys.stderr
    sys.stdout = LoggerStream(out)
    sys.stderr = LoggerStream(err, is_error=True)
    log("🛡️ Global logging redirection active.")
