from jobs.talktime_job import run_talktime_automation
from services.telegram_service import send_telegram_message
from datetime import datetime
from core.performance import save_daily_performance
import os
import traceback

LOCK_FILE = "talktime.lock"


def run_daily_talktime():

    # Prevent overlapping runs
    if os.path.exists(LOCK_FILE):
        print("⚠️ Previous run still active. Skipping...")
        send_telegram_message("⚠️ Talktime skipped (previous run still active)")
        return

    open(LOCK_FILE, "w").close()

    start_time = datetime.now()

    try:
        send_telegram_message(
            f"📞 Talktime Agent Started\nTime: {start_time.strftime('%H:%M:%S')}"
        )

        run_talktime_automation()

        end_time = datetime.now()

        save_daily_performance({
            "date": str(start_time),
            "completed_at": str(end_time),
            "status": "Completed"
        })

        send_telegram_message(
            f"✅ Talktime Automation Completed\nDuration: {(end_time - start_time).seconds} seconds"
        )

    except Exception as e:

        error_message = str(e)
        traceback.print_exc()

        save_daily_performance({
            "date": str(start_time),
            "status": "Failed",
            "error": error_message
        })

        send_telegram_message(
            f"❌ Talktime Automation Failed\nError: {error_message}"
        )

    finally:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)