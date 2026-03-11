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

def escape_html(text):
    """Escape HTML special characters."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def send_telegram_message(msg, reply_markup=None, chat_id=None):
    """Send a text message via current active bot with chunking and HTML support."""
    # Intercept web dashboard messages and route to logs instead of Telegram
    if chat_id == 88888888:
        log(f"📩 [System]: {msg}")
        return

    token = selector.active_token
    target_chat = chat_id or TELEGRAM_CHAT_ID
    
    if not token or not target_chat:
        log("⚠️ Telegram configuration missing. Skipping message.")
        return
    
    # Clean message for HTML mode
    # Note: We don't automatically escape everything because we might want <b> etc.
    # But for safety in standard logs/outputs, we should provide a way to escape.
    # For now, we'll try to send as-is, but if it fails, we fall back to escaped plain text.

    def split_message(text, max_len=4000):
        return [text[i:i+max_len] for i in range(0, len(text), max_len)]

    chunks = split_message(str(msg))
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    
    for i, chunk in enumerate(chunks):
        # Default to HTML for better formatting support
        data = {"chat_id": target_chat, "text": chunk, "parse_mode": "HTML"}
        if reply_markup and i == len(chunks) - 1: # Only add markup to last chunk
            data["reply_markup"] = reply_markup
            
        try:
            response = requests.post(url, data=data)
            # If HTML fails (bad tags), fallback to plain escaped text
            if response.status_code == 400:
                # Check if it's a parse mode error
                reason = response.json().get("description", "")
                if "can't parse" in reason.lower() or "entities" in reason.lower():
                    data["text"] = escape_html(chunk)
                    data.pop("parse_mode", None)
                    response = requests.post(url, data=data)
                
                if response.status_code == 400:
                    description = response.json().get("description", "Unknown error")
                    log(f"⚠️ Telegram 400 on chunk {i+1}: {description}. (Check chat ID or bot permissions)")
                    return # Stop trying chunks for this message
            
            response.raise_for_status()
        except Exception as e:
            log(f"❌ Failed to send Telegram message: {e}")

def broadcast_to_allowed_users(msg, reply_markup=None):
    """Broadcast a message to all users in TELEGRAM_ALLOWED_USERS."""
    from config.settings import TELEGRAM_ALLOWED_USERS
    if not TELEGRAM_ALLOWED_USERS:
        return
        
    # Split by comma or space
    user_ids = [uid.strip() for uid in TELEGRAM_ALLOWED_USERS.replace(",", " ").split() if uid.strip()]
    
    for uid in user_ids:
        try:
            send_telegram_message(msg, reply_markup=reply_markup, chat_id=uid)
        except Exception as e:
            log(f"Failed broadcasting to {uid}: {e}")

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
