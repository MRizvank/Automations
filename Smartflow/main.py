import argparse
import sys
import signal
import os
import threading

from core.scheduler import start_scheduler
from core.bot import start_bot
from jobs.campaign import run_campaign_automation
from jobs.talktime import run_talktime_automation


# ==========================================
# GLOBAL SHUTDOWN FLAG
# ==========================================

shutdown_event = threading.Event()


def handle_shutdown(signum=None, frame=None):
    print("\n🛑 Smartflow shutting down gracefully...")
    shutdown_event.set()
    sys.exit(0)


# Register signal handlers (Ctrl+C, kill)
signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():
    parser = argparse.ArgumentParser(description="Smartflow Automation Engine")

    parser.add_argument(
        "--mode",
        choices=["scheduler", "campaign", "talktime", "bot", "kill"],
        default="scheduler",
        help="Run mode: scheduler (default), campaign, talktime, bot, or kill"
    )

    args = parser.parse_args()

    if args.mode == "scheduler":
        print("🚀 Starting Smartflow Scheduler...")
        start_scheduler()

    elif args.mode == "campaign":
        print("📢 Running Campaign Automation...")
        run_campaign_automation()

    elif args.mode == "talktime":
        print("📞 Running Talktime Automation...")
        run_talktime_automation()

    elif args.mode == "bot":
        print("🤖 Starting Telegram Bot Control...")
        start_bot()

    elif args.mode == "kill":
        print("🛑 Killing Smartflow process...")
        os._exit(0)  # immediate force exit


if __name__ == "__main__":
    main()