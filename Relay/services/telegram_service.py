import requests
import os
from config.settings import TELEGRAM_BOT_TOKENS, TELEGRAM_CHAT_ID
from core.logger import log

class BotSelector:
    """Manages multiple Telegram bot tokens and handles failover/switching."""
    
    def __init__(self, tokens):
        self.tokens = tokens
        self.current_index = 0
        self._active_token = self.tokens[0] if self.tokens else None

    @property
    def active_token(self):
        return self._active_token

    def switch_bot(self):
        """Switch to the next available token in the list."""
        if not self.tokens:
            return False
        
        self.current_index = (self.current_index + 1) % len(self.tokens)
        self._active_token = self.tokens[self.current_index]
        log(f"🔄 Switched to Bot #{self.current_index + 1}")
        return True

    def validate_current_bot(self):
        """Check if the current bot token is valid and not in conflict."""
        if not self._active_token:
            return False
        
        url = f"https://api.telegram.org/bot{self._active_token}/getMe"
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                # To check for 409 Conflict, we'd ideally try getUpdates, 
                # but doing that here might interfere with polling.
                # For now, we assume 200 OK means valid token.
                return True
            log(f"⚠️ Bot #{self.current_index + 1} validation failed: {response.status_code}")
            return False
        except Exception as e:
            log(f"❌ Bot validation error: {e}")
            return False

# Global bot selector instance
selector = BotSelector(TELEGRAM_BOT_TOKENS)

def send_telegram_message(msg, reply_markup=None, chat_id=None):
    """Send a text message via current active bot."""
    # Intercept web dashboard messages and route to logs instead of Telegram
    if chat_id == 88888888:
        log(f"📩 [System]: {msg}")
        return

    token = selector.active_token
    target_chat = chat_id or TELEGRAM_CHAT_ID
    
    if not token or not target_chat:
        log("⚠️ Telegram configuration missing. Skipping message.")
        return
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = {"chat_id": target_chat, "text": msg, "parse_mode": "Markdown"}
    if reply_markup:
        data["reply_markup"] = reply_markup
        
    try:
        response = requests.post(url, data=data)
        response.raise_for_status()
    except Exception as e:
        if "400 Client Error" in str(e):
            log("⚠️ Markdown parse fallback triggered due to 400 Error...")
            data.pop("parse_mode", None)
            try:
                response = requests.post(url, data=data)
                response.raise_for_status()
            except Exception as e2:
                log(f"❌ Failed to send Telegram message (fallback): {e2}")
        else:
            log(f"❌ Failed to send Telegram message: {e}")

def send_telegram_file(path, chat_id=None):
    """Send a file via current active bot."""
    token = selector.active_token
    target_chat = chat_id or TELEGRAM_CHAT_ID
    
    if not token or not target_chat:
        log("⚠️ Telegram configuration missing. Skipping file send.")
        return

    if not os.path.exists(path):
        log(f"⚠️ File not found: {path}. Skipping.")
        return

    url = f"https://api.telegram.org/bot{token}/sendDocument"
    try:
        with open(path, "rb") as f:
            response = requests.post(url, files={"document": f}, data={"chat_id": target_chat})
            response.raise_for_status()
    except Exception as e:
        log(f"❌ Failed to send Telegram file: {e}")

def get_updates(offset=None):
    """Get latest messages from current active bot."""
    token = selector.active_token
    if not token:
        log("⚠️ Telegram BOT_TOKEN missing.")
        return []
    
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    params = {"timeout": 30, "offset": offset}
    try:
        response = requests.get(url, params=params)
        
        # If conflict, signal to switch bot
        if response.status_code == 409:
            log("🚫 Bot Conflict (409) detected. Attempting failover...")
            if selector.switch_bot():
                return [] # Return empty and retry in next loop
        
        response.raise_for_status()
        return response.json().get("result", [])
    except Exception as e:
        log(f"❌ Failed to get Telegram updates: {e}")
        return []

def switch_to_available_bot():
    """Try finding a working bot from the list."""
    initial_index = selector.current_index
    while True:
        if selector.validate_current_bot():
            log(f"✅ Bot #{selector.current_index + 1} is available and active.")
            return True
        
        if not selector.switch_bot():
            break
            
        if selector.current_index == initial_index:
            break
            
    log("☠️ CRITICAL: No available Telegram bots found in configuration.")
    return False
