
import time
import os

from config.settings import TELEGRAM_ALLOWED_USERS
from services.telegram_service import send_telegram_message, send_typing_action, get_updates, selector
from core.logger import log
from core.bot_bridge import feed_input, is_waiting
from core.memory import save_message, load_chat_history
from services.llm_service import ask_llm

# NEW ROUTER
from core.bot_router import route_command, get_main_menu
from workflows.approval_workflow import handle_approval_workflow


# ==========================================
# AUTHORIZATION
# ==========================================

_authorized_cache = {}
_auth_last_refresh = 0
AUTH_TTL = 300  # 5 minutes

def is_authorized(user_id):
    global _auth_last_refresh, _authorized_cache
    
    now = time.time()
    if now - _auth_last_refresh > AUTH_TTL:
        if TELEGRAM_ALLOWED_USERS:
            _authorized_cache = {u.strip(): True for u in str(TELEGRAM_ALLOWED_USERS).split(",")}
        else:
            log("⚠️ TELEGRAM_ALLOWED_USERS not set.")
            _authorized_cache = {}
        _auth_last_refresh = now
        
    return str(user_id) in _authorized_cache


# ==========================================
# MAIN BOT LOOP
# ==========================================

from core.reliability import safe_execute, structured_log

def process_single_update(update, offset_container):
    """Process a single Telegram update in a safe wrapper."""
    offset_container['offset'] = update.get("update_id") + 1
    message = update.get("message")

    if not message:
        return

    user = message.get("from", {})
    user_id = user.get("id")
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text", "").strip()

    if not text:
        return

    log(f"📩 Message from {user_id}: {text[:100]}")

    # Structured log for every incoming message
    structured_log(
        component="bot",
        operation="message_received",
        status="success",
        extra={"user_id": user_id, "chat_id": chat_id, "text_preview": text[:80]},
    )

    # 1. Interactive job check
    if is_waiting(chat_id):
        feed_input(chat_id, text)
        return

    # 2. Authorization
    if not is_authorized(user_id):
        send_telegram_message(f"⚠️ Access Denied. ID: {user_id}", chat_id=chat_id)
        log(f"🚫 Unauthorized access attempt from {user_id}")
        structured_log(
            component="bot",
            operation="auth_check",
            status="denied",
            extra={"user_id": user_id},
        )
        return

    # 3. Approval Workflow
    if handle_approval_workflow(text, chat_id):
        return

    # 4. Command Routing
    if route_command(text, chat_id):
        return

    # 5. AI Chat Section
    def chat_logic():
        from core.memory import get_user_settings
        settings = get_user_settings(chat_id)
        
        agent_mode = settings.get("agent_mode")
        preferred_model = settings.get("model")

        save_message(chat_id, "user", text)
        history = load_chat_history(chat_id, limit=25)
        
        # Show typing indicator while LLM processes
        send_typing_action(chat_id=chat_id)
        
        # Inject System Awareness
        sys_msg = {
            "role": "system", 
            "content": f"You are the Relay v5.0 Pro AI Interface operating as persona: {agent_mode or 'Default'}. Be proactive, professional, and detailed. You are running on Windows. Provide code solutions in Markdown blocks. To send a file to the user, include '[DOWNLOAD:path/to/file]' in your response."
        }
        
        start = time.time()
        response = ask_llm([sys_msg] + history, model_hint=agent_mode, model_override=preferred_model)
        elapsed = round(time.time() - start, 2)
        
        save_message(chat_id, "assistant", response)
        send_telegram_message(response, chat_id=chat_id)

        # Handle automated file delivery
        import re
        file_matches = re.findall(r'\[DOWNLOAD:([^\]]+)\]', response)
        for fpath in file_matches:
            fpath = fpath.strip().replace('"', '').replace("'", "")
            if os.path.exists(fpath):
                from services.telegram_service import send_telegram_file
                send_telegram_file(fpath, chat_id=chat_id)
        
        # Log chat interaction
        structured_log(
            component="bot",
            operation="ai_chat",
            status="success",
            latency_ms=round(elapsed * 1000),
            extra={
                "chat_id": chat_id,
                "model_hint": agent_mode,
                "response_length": len(response),
            },
        )
        return True

    safe_execute(
        chat_logic,
        component="bot",
        operation="ai_chat",
        fallback_value="⚠️ AI temporarily unavailable.",
        notify=True
    )

def start_bot():
    from services.telegram_service import selector
    log(f"🚀 Relay AI Bot Started (Bot #{selector.current_index + 1})...")

    offset_container = {'offset': None}
    last_token = selector.active_token

    while True:
        try:
            # Check if failover happened
            if selector.active_token != last_token:
                log(f"🔄 Bot token changed. Resetting update offset.")
                offset_container['offset'] = None
                last_token = selector.active_token

            # Wrap polling in safe_execute
            updates = safe_execute(
                get_updates, offset_container['offset'],
                component="bot",
                operation="polling",
                max_retries=1,
                fallback_value=[],
                notify=False
            )

            for update in updates:
                process_single_update(update, offset_container)

            time.sleep(1)

        except Exception as e:
            log(f"❌ Bot polling error: {e}")
            time.sleep(5)


if __name__ == "__main__":
    start_bot()
