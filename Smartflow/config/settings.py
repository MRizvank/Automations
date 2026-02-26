import os
from dotenv import load_dotenv
from pathlib import Path

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file
env_path = BASE_DIR / "config" / ".env"
load_dotenv(dotenv_path=env_path)

# Telegram Settings
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TELEGRAM_ALLOWED_USERS = os.getenv("TELEGRAM_ALLOWED_USERS")

# LLM Settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MODEL_VERSION = os.getenv("MODEL_VERSION", "claude-3-haiku-20240307")
OPENAI_API_KEY = os.getenv("OpenAI") # Note: .env uses "OpenAI"

# API Tokens
OPENCLAW_GATEWAY_TOKEN = os.getenv("OPENCLAW_GATEWAY_TOKEN")
BRAVE_SEARCH_API_KEY = os.getenv("BRAVE_SEARCH_API_KEY")

# Cloudphone Credentials
CLOUDPHONE_USERNAME = os.getenv("CLOUDPHONE_USERNAME")
CLOUDPHONE_PASSWORD = os.getenv("CLOUDPHONE_PASSWORD")

# Scheduler Settings
DEFAULT_DAILY_TIME = os.getenv("DEFAULT_DAILY_TIME", "09:00")
