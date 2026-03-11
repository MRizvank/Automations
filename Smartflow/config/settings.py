import os
from dotenv import load_dotenv
from pathlib import Path

# ==========================================
# BASE DIRECTORY
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file
env_path = BASE_DIR / "config" / ".env"
load_dotenv(dotenv_path=env_path)

DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "admin123")
MONGO_URI = os.getenv("MONGO_URI", "")


# ==========================================
# TELEGRAM SETTINGS
# ==========================================

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

tokens_str = os.getenv("TELEGRAM_BOT_TOKENS", "")
TELEGRAM_BOT_TOKENS = [t.strip() for t in tokens_str.split(",") if t.strip()]

if not TELEGRAM_BOT_TOKENS and TELEGRAM_BOT_TOKEN:
    TELEGRAM_BOT_TOKENS = [TELEGRAM_BOT_TOKEN]

TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TELEGRAM_ALLOWED_USERS = os.getenv("TELEGRAM_ALLOWED_USERS")


# ==========================================
# LLM SETTINGS
# ==========================================

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # default to local
MODEL_VERSION = os.getenv("MODEL_VERSION", "qwen2.5:7b")
RESEARCH_MODEL = os.getenv("RESEARCH_MODEL", "qwen2.5-coder:7b-instruct-q4_K_M")
CODING_MODEL = os.getenv("CODING_MODEL", "qwen2.5-coder:7b-instruct-q4_K_M")

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Ollama (local)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")


# ==========================================
# SMARTFLO API SETTINGS
# ==========================================

SMARTFLO_BASE_URL = os.getenv(
    "SMARTFLO_BASE_URL",
    "https://api-smartflo.tatateleservices.com/v1"
)

SMARTFLO_USERNAME = os.getenv("CLOUDPHONE_USERNAME")
SMARTFLO_PASSWORD = os.getenv("CLOUDPHONE_PASSWORD")

SMARTFLO_TIMEOUT = int(os.getenv("SMARTFLO_TIMEOUT", "15"))


# ==========================================
# AGENT SETTINGS
# ==========================================

MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "5"))
AGENT_SAFE_MODE = os.getenv("AGENT_SAFE_MODE", "true").lower() == "true"

# Restrict file modification to specific directories
AGENT_ALLOWED_PATH = os.getenv("AGENT_ALLOWED_PATH", str(BASE_DIR))


# ==========================================
# API TOKENS (OTHER SERVICES)
# ==========================================

OPENCLAW_GATEWAY_TOKEN = os.getenv("OPENCLAW_GATEWAY_TOKEN")
BRAVE_SEARCH_API_KEY = os.getenv("BRAVE_SEARCH_API_KEY")


# ==========================================
# CLOUDPHONE CREDENTIALS
# ==========================================

CLOUDPHONE_USERNAME = os.getenv("CLOUDPHONE_USERNAME")
CLOUDPHONE_PASSWORD = os.getenv("CLOUDPHONE_PASSWORD")


# ==========================================
# SCHEDULER SETTINGS
# ==========================================

DEFAULT_DAILY_TIME = os.getenv("DEFAULT_DAILY_TIME", "09:00")


# ==========================================
# RELIABILITY GOVERNOR SETTINGS
# ==========================================

# Retry & Fallback
RELIABILITY_MAX_RETRIES = int(os.getenv("RELIABILITY_MAX_RETRIES", "2"))
RELIABILITY_TASK_TIMEOUT_S = int(os.getenv("RELIABILITY_TASK_TIMEOUT_S", "300"))

# Iteration Guards
REACT_MAX_ITERATIONS = int(os.getenv("REACT_MAX_ITERATIONS", "5"))

# LLM Guard
LLM_LATENCY_THRESHOLD_S = int(os.getenv("LLM_LATENCY_THRESHOLD_S", "60"))
CONSECUTIVE_LLM_FAIL_LIMIT = int(os.getenv("CONSECUTIVE_LLM_FAIL_LIMIT", "3"))

# Alerting
HEALTH_SCORE_ALERT_THRESHOLD = int(os.getenv("HEALTH_SCORE_ALERT_THRESHOLD", "60"))
TOOL_FAILURE_RATE_THRESHOLD = float(os.getenv("TOOL_FAILURE_RATE_THRESHOLD", "0.30"))
MEMORY_USAGE_ALERT_PERCENT = int(os.getenv("MEMORY_USAGE_ALERT_PERCENT", "85"))
ALERT_COOLDOWN_S = int(os.getenv("ALERT_COOLDOWN_S", "300"))

# Circuit Breaker
CB_OLLAMA_FAILURE_THRESHOLD = int(os.getenv("CB_OLLAMA_FAILURE_THRESHOLD", "5"))
CB_OLLAMA_RECOVERY_TIMEOUT = int(os.getenv("CB_OLLAMA_RECOVERY_TIMEOUT", "60"))
CB_TELEGRAM_FAILURE_THRESHOLD = int(os.getenv("CB_TELEGRAM_FAILURE_THRESHOLD", "3"))
CB_TELEGRAM_RECOVERY_TIMEOUT = int(os.getenv("CB_TELEGRAM_RECOVERY_TIMEOUT", "120"))

# Concurrency
MAX_CONCURRENT_LLM = int(os.getenv("MAX_CONCURRENT_LLM", "2"))
MAX_NESTED_AGENTS = int(os.getenv("MAX_NESTED_AGENTS", "3"))