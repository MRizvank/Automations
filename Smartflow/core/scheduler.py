import schedule
import time
from core.runner import run_daily_talktime
from jobs.summary_weekly import run_weekly_talktime_summary
from jobs.summary_monthly import run_monthly_talktime_summary


def start_scheduler():
    # Midday
    schedule.every().day.at("12:35").do(run_daily_talktime)

    # Afternoon
    schedule.every().day.at("15:35").do(run_daily_talktime)

    # Evening
    schedule.every().day.at("17:35").do(run_daily_talktime)

    # Weekly summary every Monday morning
    schedule.every().monday.at("09:30").do(run_weekly_talktime_summary)

    # Monthly summary every 30 days
    schedule.every(30).days.do(run_monthly_talktime_summary)

    print("📅 Smartflow Scheduler Started...")

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    start_scheduler()