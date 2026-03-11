import os
import shutil
from datetime import datetime

LOG_DIR = "logs"
MAIN_LOG = os.path.join(LOG_DIR, "relay.log")
RECENT_LOG = os.path.join(LOG_DIR, "recent.log")

def rotate_logs():
    if not os.path.exists(LOG_DIR):
        print("Logs directory not found.")
        return

    # Archive the main log
    if os.path.exists(MAIN_LOG):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_name = f"relay_archive_{timestamp}.log"
        archive_path = os.path.join(LOG_DIR, archive_name)
        
        shutil.move(MAIN_LOG, archive_path)
        print(f"✅ Archived old logs to {archive_name}")
    
    # Clear the recent log
    if os.path.exists(RECENT_LOG):
        with open(RECENT_LOG, "w") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] System: Logs rotated. Fresh session started.\n")
        print("✅ Recent logs cleared.")

if __name__ == "__main__":
    rotate_logs()
