import requests
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


# =====================================
# INTERNAL: Split Long Messages
# =====================================

def _split_message(text, limit=4000):
    """Split message into chunks within Telegram limit."""
    return [text[i:i+limit] for i in range(0, len(text), limit)]


# =====================================
# SEND MESSAGE
# =====================================

def send_telegram_message(text):

    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing in .env")
        return

    chunks = _split_message(text)

    for chunk in chunks:
        response = requests.post(
            f"{BASE_URL}/sendMessage",
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk
            }
        )

        if response.status_code != 200:
            print("Telegram Error:", response.text)


# =====================================
# SEND FORMATTED MESSAGE (Markdown)
# =====================================

def send_markdown_message(text):

    chunks = _split_message(text)

    for chunk in chunks:
        response = requests.post(
            f"{BASE_URL}/sendMessage",
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk,
                "parse_mode": "Markdown"
            }
        )

        if response.status_code != 200:
            print("Telegram Markdown Error:", response.text)


# =====================================
# SEND DOCUMENT
# =====================================

def send_telegram_file(file_path):

    if not os.path.exists(file_path):
        print("File not found:", file_path)
        return

    with open(file_path, "rb") as file:
        response = requests.post(
            f"{BASE_URL}/sendDocument",
            files={"document": file},
            data={"chat_id": TELEGRAM_CHAT_ID}
        )

    if response.status_code != 200:
        print("Telegram File Upload Error:", response.text)