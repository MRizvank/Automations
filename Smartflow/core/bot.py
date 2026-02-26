import threading
import time
import json
import os

from config.settings import TELEGRAM_ALLOWED_USERS
from services.telegram import send_telegram_message, get_updates
from core.utils import log
from core.bot_bridge import feed_input, is_waiting
from jobs.talktime import run_talktime_automation
from jobs.campaign import run_campaign_automation
from core.memory import save_message, load_chat_history
from services.llm import ask_llm

# NEW MODULES
from core.learning_scheduler import run_daily_learning
from core.proposal_manager import approve_proposal
from core.llm_research_agent import run_llm_research


# ==========================================
# AUTHORIZATION
# ==========================================

def is_authorized(user_id):
    if not TELEGRAM_ALLOWED_USERS:
        log("⚠️ TELEGRAM_ALLOWED_USERS not set.")
        return False

    allowed_list = [u.strip() for u in str(TELEGRAM_ALLOWED_USERS).split(",")]
    return str(user_id) in allowed_list


# ==========================================
# MENU
# ==========================================

def get_main_menu():
    keyboard = {
        "keyboard": [
            [{"text": "📞 Run Talktime"}, {"text": "📢 Run Campaign"}],
            [{"text": "📊 System Status"}, {"text": "🧠 Learn Market"}],
            [{"text": "🤖 Check LLM"}],
            [{"text": "ℹ️ Help"}]
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False
    }
    return json.dumps(keyboard)


# ==========================================
# COMMAND HANDLER
# ==========================================

def handle_command(command, chat_id):
    cmd = command.strip()

    if cmd in ["/start", "/help", "ℹ️ Help"]:
        msg = (
            "🤖 *Smartflow AI Operator*\n\n"
            "📞 Talktime → Run report\n"
            "📢 Campaign → Run automation\n"
            "📊 Status → View logs\n"
            "🧠 Learn Market → Scan industry & generate proposal\n"
            "🤖 Check LLM → Evaluate best model for your hardware\n\n"
            "AI chat enabled for technical discussion."
        )
        send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)

    elif cmd in ["/talktime", "📞 Run Talktime"]:
        send_telegram_message("📞 Starting Talktime Automation...", chat_id=chat_id)
        threading.Thread(
            target=run_talktime_automation,
            kwargs={"chat_id": chat_id},
            daemon=True
        ).start()

    elif cmd in ["/campaign", "📢 Run Campaign"]:
        send_telegram_message("📢 Starting Campaign Automation...", chat_id=chat_id)
        threading.Thread(
            target=run_campaign_automation,
            kwargs={"chat_id": chat_id},
            daemon=True
        ).start()

    elif cmd in ["/status", "📊 System Status"]:
        from core.utils import LOG_FILE

        log_content = "No recent logs found."

        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                f.seek(0, os.SEEK_END)
                size = f.tell()
                f.seek(max(0, size - 3000))
                log_content = f.read()

        log_content = log_content.replace("`", "'")

        status_msg = (
            "📊 *Recent System Logs:*\n\n"
            "```\n"
            f"{log_content}\n"
            "```"
        )

        send_telegram_message(status_msg, reply_markup=get_main_menu(), chat_id=chat_id)

    elif cmd in ["/learn", "🧠 Learn Market"]:
        send_telegram_message("🧠 Scanning market trends...", chat_id=chat_id)
        threading.Thread(
            target=run_daily_learning,
            kwargs={"chat_id": chat_id},
            daemon=True
        ).start()

    elif cmd in ["/llmcheck", "🤖 Check LLM"]:
        send_telegram_message("🤖 Evaluating best LLM for your system...", chat_id=chat_id)
        threading.Thread(
            target=run_llm_research,
            kwargs={"chat_id": chat_id},
            daemon=True
        ).start()

    else:
        send_telegram_message(
            f"❓ Unknown command: {cmd}.",
            reply_markup=get_main_menu(),
            chat_id=chat_id
        )


# ==========================================
# MAIN BOT LOOP
# ==========================================

def start_bot():
    log("🚀 Smartflow AI Bot Started...")

    offset = None

    while True:
        try:
            updates = get_updates(offset)

            for update in updates:
                offset = update.get("update_id") + 1
                message = update.get("message")

                if not message:
                    continue

                user = message.get("from", {})
                user_id = user.get("id")
                chat_id = message.get("chat", {}).get("id")
                text = message.get("text", "").strip()

                if not text:
                    continue

                log(f"Message from {user_id}: {text}")

                # Interactive job check
                if is_waiting(chat_id):
                    feed_input(chat_id, text)
                    continue

                # Authorization
                if not is_authorized(user_id):
                    send_telegram_message(
                        f"⚠️ Access Denied. ID: {user_id}",
                        chat_id=chat_id
                    )
                    continue

                # =====================================
                # APPROVAL WORKFLOW
                # =====================================

                if text.startswith("APPROVE"):
                    try:
                        proposal_id = int(text.split()[1])
                        approve_proposal(proposal_id)
                        send_telegram_message(
                            f"✅ Proposal {proposal_id} approved.",
                            chat_id=chat_id
                        )
                    except:
                        send_telegram_message(
                            "Invalid approval format. Use: APPROVE <id>",
                            chat_id=chat_id
                        )
                    continue

                if text.startswith("REJECT"):
                    send_telegram_message(
                        "❌ Proposal rejected.",
                        chat_id=chat_id
                    )
                    continue

                # =====================================
                # COMMAND ROUTING
                # =====================================

                if text.startswith("/") or text in [
                    "📞 Run Talktime",
                    "📢 Run Campaign",
                    "📊 System Status",
                    "🧠 Learn Market",
                    "🤖 Check LLM",
                    "ℹ️ Help"
                ]:
                    handle_command(text, chat_id)
                    continue

                # =====================================
                # AI CHAT SECTION
                # =====================================

                try:
                    save_message(chat_id, "user", text)
                    history = load_chat_history(chat_id, limit=15)
                    response = ask_llm(history)
                    save_message(chat_id, "assistant", response)

                except Exception as e:
                    log(f"LLM Error: {e}")
                    response = "⚠️ AI temporarily unavailable."

                send_telegram_message(response, chat_id=chat_id)

            time.sleep(1)

        except Exception as e:
            log(f"❌ Bot polling error: {e}")
            time.sleep(5)


if __name__ == "__main__":
    start_bot()