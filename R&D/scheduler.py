import schedule
import time
from daily_agent import run_daily
from weekly_agent import run_weekly
from monthly_agent import run_monthly

schedule.every().day.at("09:00").do(run_daily)
schedule.every().monday.at("09:30").do(run_weekly)
schedule.every().month.at("10:00").do(run_monthly)

while True:
    schedule.run_pending()
    time.sleep(60)