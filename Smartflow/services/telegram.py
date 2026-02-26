import requests
import os
from config.settings import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from core.utils import log

def send_telegram_message(msg, reply_markup=None, chat_id=None):
    """Send a text message via Telegram."""
    target_chat = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target_chat:
        log("⚠️ Telegram configuration missing. Skipping message.")
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": target_chat, "text": msg, "parse_mode": "Markdown"}
    if reply_markup:
        data["reply_markup"] = reply_markup
        
    try:
        response = requests.post(url, data=data)
        response.raise_for_status()
    except Exception as e:
        log(f"❌ Failed to send Telegram message: {e}")

def send_telegram_file(path, chat_id=None):
    """Send a file via Telegram."""
    target_chat = chat_id or TELEGRAM_CHAT_ID
    if not TELEGRAM_BOT_TOKEN or not target_chat:
        log("⚠️ Telegram configuration missing. Skipping file send.")
        return

    if not os.path.exists(path):
        log(f"⚠️ File not found: {path}. Skipping.")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument"
    try:
        with open(path, "rb") as f:
            response = requests.post(url, files={"document": f}, data={"chat_id": target_chat})
            response.raise_for_status()
    except Exception as e:
        log(f"❌ Failed to send Telegram file: {e}")

def get_updates(offset=None):
    """Get latest messages from Telegram."""
    if not TELEGRAM_BOT_TOKEN:
        log("⚠️ Telegram BOT_TOKEN missing.")
        return []
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    params = {"timeout": 30, "offset": offset}
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json().get("result", [])
    except Exception as e:
        log(f"❌ Failed to get Telegram updates: {e}")
        return []