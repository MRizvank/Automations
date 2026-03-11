import os
import json
from datetime import datetime

# Paths
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "recent.log")
FULL_LOG_FILE = os.path.join(LOG_DIR, "relay.log")

_last_msg = ""
_last_time = 0

def log(msg: str):
    """
    Simple logger with timestamp, full history, and recent log for bot view.
    Includes terminal deduplication to prevent spam from multi-process overlap.
    """
    global _last_msg, _last_time
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {msg}"
    
    # 0. Terminal Deduplication (Prevent identical logs within 1s)
    now = datetime.now().timestamp()
    if msg == _last_msg and (now - _last_time < 0.8):
        return
        
    _last_msg = msg
    _last_time = now
    
    print(log_entry, flush=True)
    
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        
        # 1. Append to full log (persistent history)
        with open(FULL_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
            
        # 2. Maintain recent.log (last 50 lines for Telegram bot)
        # Reading/writing for 50 lines is acceptable but we can keep it in memory if needed
        lines = []
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
        
        lines.append(log_entry + "\n")
        
        # 3. Daily JSON log for testing/errors (Append-only approach)
        daily_log_file = os.path.join(LOG_DIR, "logs_daily.jsonl") # Use JSONL for efficiency
        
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
            
        # 4. Truncate recent.log to 50 lines
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.writelines(lines[-50:])
            
    except Exception as e:
        # Fallback to print if file logging fails to avoid recursion or silence
        print(f"CRITICAL: Failed to write to log file: {e}")
