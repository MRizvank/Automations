import schedule
import time
from core.runner import run_daily_talktime
from jobs.report_job import run_weekly_talktime_summary, run_monthly_talktime_summary
from core.logger import log
from jobs.whatsapp_job import run_whatsapp_image_job

def start_scheduler():
    # Midday
    schedule.every().day.at("12:35").do(run_daily_talktime)
    schedule.every().day.at("09:00").do(run_whatsapp_image_job)

    # Afternoon
    schedule.every().day.at("15:35").do(run_daily_talktime)

    # Evening
    schedule.every().day.at("17:35").do(run_daily_talktime)

    # Weekly summary every Monday morning
    schedule.every().monday.at("09:30").do(run_weekly_talktime_summary)

    # Monthly summary every 30 days
    schedule.every(30).days.do(run_monthly_talktime_summary)

    log("📅 Relay Scheduler Started...")

    last_heartbeat = time.time()

    while True:
        schedule.run_pending()
        
        # Log heartbeat every hour
        if time.time() - last_heartbeat > 3600:
            log("💓 Scheduler Heartbeat: Service is active and waiting for next job.")
            last_heartbeat = time.time()
            
        time.sleep(30)


if __name__ == "__main__":
    start_scheduler()