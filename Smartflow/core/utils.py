import os
from datetime import datetime

# Path for recent logs (accessible by the bot)
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "recent.log")

def log(msg):
    """Simple logger with timestamp and persistent recent log file."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    log_entry = f"[{timestamp}] {msg}"
    print(log_entry)
    
    # Write to recent.log
    try:
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        
        # Append and truncate to last 30 lines
        lines = []
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
        
        lines.append(log_entry + "\n")
        
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.writelines(lines[-30:])
    except Exception as e:
        print(f"Failed to write to log file: {e}")
