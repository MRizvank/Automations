import requests
import json
import hashlib
import time
import os
import threading
from core.logger import log

# Adaptive imports
try:
    from agents.system_monitor import quick_status, get_adaptive_config
    from agents.adaptive_learning import (
        record_interaction, record_error,
        update_response_metrics, get_best_model
    )
    ADAPTIVE_ENABLED = True
except ImportError:
    ADAPTIVE_ENABLED = False

# 🛡️ Reliability Governor imports
try:
    from core.reliability import (
        structured_log, llm_guard, validate_llm_response,
        ConcurrencyGuard,
    )
    from core.observability import metrics_collector
    from core.circuit_breaker import ollama_breaker
    RELIABILITY_ENABLED = True
except ImportError:
    RELIABILITY_ENABLED = False

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"

# Caches & Locks
LLM_CACHE_FILE = os.path.join("data", "llm_cache.json")
EMBED_CACHE_FILE = os.path.join("data", "embed_cache.json")

_cache = {}
_embed_cache = {}

_cache_lock = threading.Lock()
_embed_lock = threading.Lock()
_file_lock = threading.Lock()
_dirty_cache = False       # Track if LLM cache needs saving
_dirty_embed_cache = False # Track if embed cache needs saving

# Concurrency gate — prevents Ollama starvation
_llm_semaphore = threading.Semaphore(2)  # Max 2 concurrent LLM calls

def _load_cache():
    """Load the LLM and embedding response caches from disk."""
    global _cache, _embed_cache
    
    with _file_lock:
        if os.path.exists(LLM_CACHE_FILE):
            try:
                with open(LLM_CACHE_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        _cache = loaded
                        log(f"📦 LLM cache loaded: {len(_cache)} entries")
            except Exception as e:
                log(f"⚠️ Error loading LLM cache: {e}")
        
        if os.path.exists(EMBED_CACHE_FILE):
            try:
                with open(EMBED_CACHE_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        _embed_cache = loaded
                        log(f"📦 Embed cache loaded: {len(_embed_cache)} entries")
            except Exception as e:
                log(f"⚠️ Error loading Embed cache: {e}")


def _save_cache_immediately(cache_type="llm"):
    """Save the requested cache to disk with thread safety."""
    target_file = LLM_CACHE_FILE if cache_type == "llm" else EMBED_CACHE_FILE
    target_data = _cache if cache_type == "llm" else _embed_cache
    lock = _cache_lock if cache_type == "llm" else _embed_lock

    try:
        os.makedirs(os.path.dirname(target_file), exist_ok=True)
        with lock:
            snapshot = target_data.copy()
            
        with _file_lock:
            temp_file = target_file + ".tmp"
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(snapshot, f)
            
            if os.path.exists(target_file):
                os.remove(target_file)
            os.rename(temp_file, target_file)
    except Exception as e:
        log(f"⚠️ Error saving {cache_type} cache: {e}")


def _background_cache_saver():
    """Background worker to save caches periodically if dirty."""
    global _dirty_cache, _dirty_embed_cache
    while True:
        time.sleep(30)  # Save every 30 seconds if changed
        if _dirty_cache:
            _save_cache_immediately("llm")
            _dirty_cache = False
        if _dirty_embed_cache:
            _save_cache_immediately("embed")
            _dirty_embed_cache = False


def _manage_cache_size(target_dict, lock, max_size=500):
    """LRU-style cleanup: remove oldest entries if cache exceeds max_size."""
    with lock:
        if len(target_dict) > max_size:
            try:
                sorted_keys = sorted(
                    target_dict.keys(), 
                    key=lambda k: target_dict[k].get('timestamp', 0) if isinstance(target_dict[k], dict) else 0
                )
                to_remove = len(target_dict) - (max_size // 2)
                for i in range(to_remove):
                    target_dict.pop(sorted_keys[i], None)
                log(f"🧹 Cache Cleaned: Removed {to_remove} oldest entries.")
            except:
                keys = list(target_dict.keys())
                for i in range(len(keys) // 2):
                    target_dict.pop(keys[i], None)


# Initialize caches
_load_cache()
threading.Thread(target=_background_cache_saver, daemon=True).start()


# ==========================================
# MODEL CONFIGURATION
# ==========================================

ROLES = {
    "orchestrator": "llama3.2:3b",
    "researcher": "llama3.2:3b",
    "developer": "qwen2.5-coder:7b-instruct-q4_K_M",
    "critic": "qwen2.5:7b-instruct-q4_K_M",
    "planner": "qwen2.5:7b-instruct-q4_K_M",
}

ANALYSIS_MODEL = ROLES["critic"]
FAST_MODEL = "llama3.2:1b"
EMBED_MODEL = "nomic-embed-text:latest"

# Optimized system prompt — concise to reduce token overhead
SYSTEM_PROMPT = """You are 'Relay v5.0 Pro', a high-performance infrastructure intelligence engine running on Windows.

TECHNICAL GUIDELINES:
1. RESPONSE STYLE: Professional, ultra-concise, and technical. No fluff.
2. CODE: Always use Markdown code blocks with appropriate language tags. Ensure code is optimized for Windows (PowerShell/CMD where applicable).
3. ACCURACY: Prioritize technical precision. If unsure, state limitations.
4. ROLE: You help with system automation, research, and troubleshooting.

RULES:
- Direct, technical, structured responses only
- No filler, no emojis, no conversational preamble
- Use bullet points and headings for clarity
- All actions are advisory — human approval required
- For file operations: respond with strict JSON only
- Never invent APIs, libraries, or files
- If uncertain: say "Insufficient context"
- To send a file to the user, include '[DOWNLOAD:path/to/file]' in your response.

CAPABILITIES: Log analysis, Python debugging, architecture review, workflow optimization, structured proposals, market evaluation, file operations (read/write/delete as JSON).

ERROR ANALYSIS: Identify root cause → explain why → provide minimal fix → suggest prevention.
"""


# ==========================================
# MODEL ROUTING LOGIC
# ==========================================

def is_coding_task(chat_history: list) -> bool:
    """Detect if the user request is code-related."""
    if not chat_history: return False
    
    msg = chat_history[-1].get("content", "").lower()
    coding_keywords = {
        "code", "python", "function", "class", "script", "refactor", "rewrite", 
        "bug", "error", "stack trace", "implementation", "write code", "coding",
        "import", "def ", "class ", "git", "repo", "test", "unittest", "pytest"
    }
    return any(k in msg for k in coding_keywords)

def is_research_task(chat_history: list) -> bool:
    """Detect if the user request is research/analysis related."""
    if not chat_history: return False
    
    msg = chat_history[-1].get("content", "").lower()
    research_keywords = {
        "research", "market", "trend", "analyze", "comparison", "valuation",
        "forecast", "predict", "strategy", "proposal", "evaluate", "investigate",
        "discovery", "impact", "industry", "sector"
    }
    return any(k in msg for k in research_keywords)


# ==========================================
# PROMPT FORMATTER
# ==========================================

def format_chat_history(chat_history, custom_system=None):
    chat_history = chat_history[-25:]

    sys_p: str = str(custom_system if custom_system else SYSTEM_PROMPT)
    formatted: str = sys_p + "\n\n"

    for msg in chat_history:
        role = msg["role"]
        if role == "system":
            continue
            
        content = msg["content"].strip()

        if role == "user":
            formatted += f"User: {content}\n"
        elif role == "assistant":
            formatted += f"Assistant: {content}\n"

    formatted += "Assistant: "
    return formatted


# ==========================================
# MODEL CALL
# ==========================================

def call_model(model, prompt, num_predict=None, timeout=None):
    """Call Ollama with optimized parameters, circuit breaking, and full logging."""
    # Get adaptive settings if available
    adaptive_predict = 400
    adaptive_timeout = 180

    if ADAPTIVE_ENABLED:
        try:
            status = quick_status()
            cfg = status.get("config", {})
            adaptive_predict = cfg.get("num_predict", 512)
            adaptive_timeout = cfg.get("timeout", 180)
        except:
            pass

    final_predict = num_predict or adaptive_predict
    final_timeout = timeout or adaptive_timeout

    # 🛡️ Circuit breaker check
    if RELIABILITY_ENABLED and not ollama_breaker.can_execute():
        log(f"🔴 Ollama circuit breaker OPEN — rejecting call for model [{model}]")
        raise Exception("Ollama circuit breaker OPEN.")

    # Acquire semaphore to limit concurrent Ollama calls
    acquired = _llm_semaphore.acquire(timeout=final_timeout)
    if not acquired:
        log(f"⚠️ LLM concurrency limit hit — model [{model}]")
        raise Exception("LLM concurrency limit reached.")

    start_time = time.time()
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": final_predict,
                    "top_p": 0.9,
                    "top_k": 40,
                    "min_p": 0.05,
                    "repeat_penalty": 1.1,
                },
                "keep_alive": "10m"  # Keep model loaded longer to prevent cold-start 500s
            },
            timeout=final_timeout
        )

        latency_s = time.time() - start_time

        if response.status_code != 200:
            if RELIABILITY_ENABLED:
                ollama_breaker.record_failure()
            log(f"❌ Ollama HTTP {response.status_code} for model [{model}] after {latency_s:.1f}s")
            raise Exception(f"HTTP {response.status_code}")

        data = response.json()

        # 🛡️ Validate response
        if RELIABILITY_ENABLED:
            ollama_breaker.record_success()
            metrics_collector.record_model_latency(model, latency_s)

        # Log token usage
        p_tokens = data.get("prompt_eval_count", 0)
        r_tokens = data.get("eval_count", 0)
        log(f"📊 [{model}] {p_tokens}→{r_tokens} tokens | {latency_s:.1f}s")

        return data
    finally:
        _llm_semaphore.release()


# ==========================================
# MAIN LLM ENTRY
# ==========================================

def ask_llm(chat_history, model_hint=None, model_override=None):
    """
    Unified LLM entry with Phase 3 Latency Optimization.
    Routes to specialized models based on model_hint (role) or model_override.
    """
    global _dirty_cache
    
    primary_model = model_override or ROLES.get(model_hint, ANALYSIS_MODEL)
    
    # Context compression — keep system + last 19 messages
    if len(chat_history) > 20:
        chat_history = [chat_history[0]] + chat_history[-19:]

    # Build prompt
    custom_system = None
    if chat_history and chat_history[0].get("role") == "system":
        custom_system = chat_history[0]["content"]

    prompt = f"{custom_system or SYSTEM_PROMPT}\n\n"
    for msg in chat_history:
        if msg["role"] != "system":
            prompt += f"{msg['role'].upper()}: {msg['content']}\n"
    prompt += "ASSISTANT: "

    # Fast Cache Check
    cache_key = hashlib.md5((primary_model + prompt).encode()).hexdigest()
    with _cache_lock:
        if cache_key in _cache:
            log(f"⚡ Cache Hit ({primary_model})")
            return _cache[cache_key]["response"]

    # Primary Model Call
    start_time = time.time()
    try:
        log(f"🎯 Role [{model_hint or 'default'}] -> Model [{primary_model}]")
        data = call_model(primary_model, prompt)
        
        resp = data.get("response", "").strip()
        if not resp:
            raise Exception("Empty response from primary model")

        elapsed = round(time.time() - start_time, 2)

        # Cache with dirty flag (background saver handles persistence)
        with _cache_lock:
            _cache[cache_key] = {"timestamp": time.time(), "response": resp, "model": primary_model}
            _dirty_cache = True

        # Manage cache size
        _manage_cache_size(_cache, _cache_lock)

        if ADAPTIVE_ENABLED:
            record_interaction("relay_bot", prompt[:200], resp, elapsed, primary_model, True)
            update_response_metrics(primary_model, elapsed, True)

        return resp

    except Exception as e:
        log(f"⚠️ Primary Fail [{primary_model}]: {e}")
        
        # Fast Fallback
        fallback_model = FAST_MODEL if primary_model != FAST_MODEL else ROLES.get("researcher", "llama3.2:3b")
        try:
            log(f"🔄 Fallback -> {fallback_model}")
            data = call_model(fallback_model, prompt)
            resp = data.get("response", "").strip()
            if resp:
                return resp
        except Exception as e2:
            log(f"🚨 Critical LLM Failure [{fallback_model}]: {e2}")
        
        return "⚠️ Relay Intelligence offline."


# ==========================================
# EMBEDDINGS (Cached — no duplicate declarations)
# ==========================================

def get_embeddings(text):
    """
    Get vector embeddings for a string using Ollama with local caching and persistence.
    """
    global _dirty_embed_cache
    
    # Fast Cache Lookup
    with _embed_lock:
        if text in _embed_cache:
            return _embed_cache[text]

    try:
        response = requests.post(
            OLLAMA_EMBED_URL,
            json={
                "model": EMBED_MODEL,
                "prompt": text,
                "keep_alive": "10m"
            },
            timeout=30
        )
        if response.status_code == 200:
            embedding = response.json().get("embedding")
            
            if embedding:
                with _embed_lock:
                    _embed_cache[text] = embedding
                    _dirty_embed_cache = True
                
                return embedding
    except Exception as e:
        log(f"❌ Embedding error: {e}")
    return None