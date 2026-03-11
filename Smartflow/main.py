import argparse
import sys
import signal
import os
import threading
import io

# Windows UTF-8 fix
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

from core.scheduler import start_scheduler
from core.bot import start_bot
from jobs.campaign_job import run_campaign_automation
from jobs.talktime_job import run_talktime_automation
from core.logger import log

# 🔥 NEW IMPORT
from agents.agent_loop import run_agent

# 🛡️ RELIABILITY GOVERNOR
from core.reliability import install_global_exception_handler, structured_log, safe_execute
from core.error_handler import handle_exception


# ==========================================
# INSTALL GLOBAL SAFETY NET
# ==========================================

install_global_exception_handler()


# ==========================================
# GLOBAL SHUTDOWN FLAG
# ==========================================

shutdown_event = threading.Event()


def handle_shutdown(signum=None, frame=None):
    log("🛑 Relay shutting down gracefully...")
    structured_log(
        component="main",
        operation="shutdown",
        status="success",
        extra={"signal": signum},
    )
    shutdown_event.set()
    sys.exit(0)


# Register signal handlers
signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():
    parser = argparse.ArgumentParser(description="Relay Automation Engine")

    parser.add_argument(
        "--mode",
        choices=["scheduler", "campaign", "talktime", "bot", "agent", "kill"],
        default="scheduler",
        help="Run mode: scheduler (default), campaign, talktime, bot, agent, or kill"
    )

    parser.add_argument(
        "--goal",
        type=str,
        help="Goal for agent mode (e.g. 'Test GET /campaign endpoint')"
    )
    
    parser.add_argument(
        "--no-dashboard",
        action="store_true",
        help="Disable automatic dashboard start in bot mode"
    )

    args = parser.parse_args()

    # Log startup
    structured_log(
        component="main",
        operation="startup",
        status="success",
        extra={"mode": args.mode},
    )

    try:
        if args.mode == "scheduler":
            log("🚀 Starting Relay Scheduler...")
            safe_execute(
                start_scheduler,
                component="main",
                operation="start_scheduler",
                max_retries=1,
                fallback_value=None,
            )

        elif args.mode == "campaign":
            log("📢 Running Campaign Automation...")
            safe_execute(
                run_campaign_automation,
                component="main",
                operation="run_campaign",
                max_retries=1,
                fallback_value=None,
            )

        elif args.mode == "talktime":
            log("📞 Running Talktime Automation...")
            safe_execute(
                run_talktime_automation,
                component="main",
                operation="run_talktime",
                max_retries=1,
                fallback_value=None,
            )

        elif args.mode == "bot":
            if not args.no_dashboard:
                try:
                    from dashboard.server import start_dashboard
                    log("🖥️ Starting API Dashboard in background...")
                    threading.Thread(target=start_dashboard, daemon=True).start()
                    
                    # Also try to start Next.js dev server
                    def start_nextjs():
                        import subprocess
                        try:
                            log("🚀 Starting Next.js Web UI...")
                            ui_dir = os.path.join(os.getcwd(), "web-ui")
                            # Use shell=True for Windows to find npm
                            subprocess.Popen(["npm", "run", "dev"], cwd=ui_dir, shell=True)
                        except Exception as e:
                            log(f"⚠️ Could not start Next.js automatically: {e}")
                    
                    threading.Thread(target=start_nextjs, daemon=True).start()
                except Exception as e:
                    handle_exception(e, context="dashboard_start", notify=False)
                
            log("🤖 Starting Telegram Bot Control...")
            safe_execute(
                start_bot,
                component="main",
                operation="start_bot",
                max_retries=2,
                fallback_value=None,
            )

        # 🔥 NEW AGENT MODE
        elif args.mode == "agent":

            if not args.goal:
                log("⚠ Agent mode requires --goal argument.")
                return

            log("🧠 Starting Relay Engineering Agent...")
            safe_execute(
                run_agent, args.goal,
                component="main",
                operation="run_agent",
                max_retries=1,
                fallback_value=None,
            )

        elif args.mode == "kill":
            log("🛑 Killing Relay process...")
            structured_log(component="main", operation="kill", status="success")
            os._exit(0)

    except SystemExit:
        raise  # Allow clean exit
    except Exception as e:
        # Last resort — should never reach here due to safe_execute, but just in case
        handle_exception(e, context="main_entrypoint")
        log("🛡️ System survived crash. Degrading gracefully.")


if __name__ == "__main__":
    main()