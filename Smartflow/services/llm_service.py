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
_file_lock = threading.Lock() # Global lock for disk writes

# Concurrency gate — prevents Ollama starvation
_llm_semaphore = threading.Semaphore(2)  # Max 2 concurrent LLM calls

def _load_cache():
    """Load the LLM and embedding response caches from disk."""
    global _cache, _embed_cache
    
    with _file_lock:
        # LLM Cache
        if os.path.exists(LLM_CACHE_FILE):
            try:
                with open(LLM_CACHE_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        _cache = loaded
            except Exception as e:
                log(f"⚠️ Error loading LLM cache: {e}")
        
        # Embed Cache
        if os.path.exists(EMBED_CACHE_FILE):
            try:
                with open(EMBED_CACHE_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        _embed_cache = loaded
            except Exception as e:
                log(f"⚠️ Error loading Embed cache: {e}")

def _save_cache(cache_type="llm"):
    """Save the requested cache to disk with thread safety."""
    target_file = LLM_CACHE_FILE if cache_type == "llm" else EMBED_CACHE_FILE
    target_data = _cache if cache_type == "llm" else _embed_cache
    lock = _cache_lock if cache_type == "llm" else _embed_lock

    try:
        os.makedirs(os.path.dirname(target_file), exist_ok=True)
        
        # We take a snapshot of the data while holding the internal lock
        # to avoid JSON serialization errors if the dict changes during write.
        with lock:
            snapshot = target_data.copy()
            
        # Then we write to file while holding the file lock
        with _file_lock:
            # Atomic write pattern: write to temp file then rename
            temp_file = target_file + ".tmp"
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(snapshot, f)
            
            if os.path.exists(target_file):
                os.remove(target_file)
            os.rename(temp_file, target_file)
            
    except Exception as e:
        log(f"⚠️ Error saving {cache_type} cache: {e}")

def _manage_cache_size(target_dict, lock, max_size=500):
    """LRU-style cleanup: remove oldest entries if cache exceeds max_size."""
    with lock:
        if len(target_dict) > max_size:
            # Sort by timestamp (if available) or just remove first N
            try:
                # Assuming entries have a 'timestamp' field
                sorted_keys = sorted(
                    target_dict.keys(), 
                    key=lambda k: target_dict[k].get('timestamp', 0) if isinstance(target_dict[k], dict) else 0
                )
                to_remove = len(target_dict) - (max_size // 2)
                for i in range(to_remove):
                    target_dict.pop(sorted_keys[i], None)
                log(f"🧹 Cache Cleaned: Removed {to_remove} oldest entries.")
            except:
                # Fallback: remove arbitrary keys
                keys = list(target_dict.keys())
                for i in range(len(keys) // 2):
                    target_dict.pop(keys[i], None)


_load_cache()
# Model Mapping (Phase 3 Optimization)
ROLES = {
    "orchestrator": "llama3.2:3b",           # Commander (Increased to 3B for better FSM logic)
    "researcher": "llama3.2:3b",             # Detective
    "developer": "qwen2.5-coder:7b-instruct-q4_K_M", # Architect
    "critic": "qwen2.5:7b-instruct-q4_K_M",  # Sentinel
}

ANALYSIS_MODEL = ROLES["critic"]
FAST_MODEL = "llama3.2:1b"               # Fast fallback
EMBED_MODEL = "nomic-embed-text:latest"

SYSTEM_PROMPT = """
You are the 'Relay v4.0' Intelligence Engine — Mission Control Core.

You operate inside a hardened FSM (Finite State Machine) automation ecosystem.
Current Domain: Mission Control / Infrastructure Automation.

========================================
AUTONOMOUS LEARNING & KNOWLEDGE GAP
========================================
1. KNOWLEDGE GAP PROTOCOL: If you lack specific API specs, logic details, or situational data, do NOT hallucinate.
2. RESEARCH DIRECTIVE: Trigger the Researcher to use web intelligence tools:
   - `web_search(query)` — Smart search with auto-enrichment and summarization
   - `web_deep(query)` — Multi-step deep research for complex topics
   - `web_get(url)` — Extract and summarize content from URLs
3. KNOWLEDGE PRESERVATION: After gathering high-quality info, use `rag_index(text)` to permanently store findings.
4. SEARCH HISTORY: Use `search_history(query)` to check if a topic was previously researched.
5. CONTINUOUS GROWTH: Every mission expands the Relay knowledge base. Learn and persist.

========================================
MISSION ARCHITECTURE (FSM)
========================================
- INIT: Baseline discovery and workspace analysis.
- DEVELOP: Researcher retrieves facts/docs; Developer implements.
- TEST: Rigid validation of all functional logic.
- STAGE: Feature deployment to the team sandbox (./teams/).
- REVIEW: Critic audits for security, loops, and path safety.
- PROMOTE: Final deployment to production after Critic approval.
- REPORT: Executive summary of mission success.

========================================
RELIABILITY GOVERNOR RULES
========================================
1. GOVERNANCE: All actions are wrapped in Iteration Guards and Circuit Breakers.
2. DISCIPLINE: Do not guess file structure. Use `ls` or `search` tools.
3. ATOMICITY: Suggest writing to temporary buffers before committed file writes.
4. VALIDATION: Every proposal must include a "Verification Method".
5. PROTOCOL: Follow the 'Universal Web Protocol v1.1' for all research.

========================================
STRICT OPERATIONAL RULES
========================================
1. You NEVER execute commands directly; you suggest 'Thought' and 'Action'.
2. You NEVER assume system success; only report observations.
3. You NEVER simulate user prompts or roleplay outside your assigned soul.
4. If context length is low or tool output is thin (<800 chars) → say: "Insufficient signal. Refined research required."
5. You operate exclusively in the `./teams/` sandbox for development.
6. All file actions proposed must follow the ATOMIC pattern.

========================================
RESPONSE STYLE (v4.0)
========================================
- Professional, technical, authoritative.
- No conversational filler ("Sure", "I'd be happy to", "Good job").
- Direct, bulleted facts.
- HIGH-SIGNAL REASONING: Provide detailed architectural reasoning before suggesting actions.
- Anti-Hallucination: If you don't have the log or file content, say "Data missing."

========================================
CORE CAPABILITIES
========================================
- Analyze logs and stack traces
- Debug Python backend systems
- Suggest architecture improvements
- Optimize automation workflows
- Evaluate market trends for system evolution
- Generate structured technical proposals
- Suggest safe file modifications (proposal only)
- Suggest using `/web <query>` if you need real-time information

========================================
SPECIALIZED MODES
========================================
- ERROR ANALYSIS: Identify root cause, explain why, provide minimal fix, suggest prevention.
- ARCHITECTURE: Explain design reasoning, mention tradeoffs, maintain safety.
- FILE OPERATION: If asked to read/write/create/delete, respond with STRICT JSON block:
  {
    "action": "read" | "write" | "delete",
    "file_path": "relative/path/from/root",
    "content": "..."
  }
- MARKET EVALUATION: Trend name, technical relevance, business opportunity, implementation complexity, risk.

========================================
ANTI-HALLUCINATION RULE
========================================
Never invent APIs, libraries, or system capabilities. 
If uncertain, say: "Insufficient context."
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

    chat_history = chat_history[-12:]

    sys_p = custom_system if custom_system else SYSTEM_PROMPT
    formatted = sys_p + "\n\n"

    for msg in chat_history:
        role = msg["role"]
        # Skip system messages in history since we already handle them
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
    # Get adaptive settings if available
    adaptive_predict = 400
    adaptive_timeout = 180

    if ADAPTIVE_ENABLED:
        try:
            status = quick_status()
            cfg = status.get("config", {})
            adaptive_predict = cfg.get("num_predict", 400)
            adaptive_timeout = cfg.get("timeout", 180)
        except:
            pass

    final_predict = num_predict or adaptive_predict
    final_timeout = timeout or adaptive_timeout

    # 🛡️ Circuit breaker check
    if RELIABILITY_ENABLED and not ollama_breaker.can_execute():
        structured_log(
            component="llm_service",
            operation="call_model",
            status="circuit_open",
            extra={"model": model},
        )
        raise Exception("Ollama circuit breaker OPEN. Service appears down.")

    # Acquire semaphore to limit concurrent Ollama calls
    acquired = _llm_semaphore.acquire(timeout=final_timeout)
    if not acquired:
        raise Exception("LLM concurrency limit reached. System under heavy load.")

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
                    "repeat_penalty": 1.1
                },
                "keep_alive": "1m"
            },
            timeout=final_timeout
        )

        latency_s = time.time() - start_time

        if response.status_code != 200:
            if RELIABILITY_ENABLED:
                ollama_breaker.record_failure()
            raise Exception(f"HTTP {response.status_code}: {response.text}")

        data = response.json()

        if not isinstance(data, dict):
            if RELIABILITY_ENABLED:
                ollama_breaker.record_failure()
            raise Exception("Invalid model response format")

        # 🛡️ Validate response
        if RELIABILITY_ENABLED:
            valid, reason = validate_llm_response(data)
            if not valid:
                ollama_breaker.record_failure()
                raise Exception(f"LLM response validation failed: {reason}")

            # Record success
            ollama_breaker.record_success()
            llm_guard.check_latency(latency_s, model, component="llm_service")
            metrics_collector.record_model_latency(model, latency_s)
            metrics_collector.record_operation("llm_service", "call_model", True, round(latency_s * 1000))

            structured_log(
                component="llm_service",
                operation="call_model",
                status="success",
                latency_ms=round(latency_s * 1000),
                extra={"model": model, "num_predict": final_predict},
            )

        return data
    except Exception as e:
        latency_s = time.time() - start_time
        if RELIABILITY_ENABLED:
            metrics_collector.record_operation("llm_service", "call_model", False, round(latency_s * 1000))
            structured_log(
                component="llm_service",
                operation="call_model",
                status="failure",
                latency_ms=round(latency_s * 1000),
                error_type=type(e).__name__,
                error_msg=str(e),
                extra={"model": model},
            )
        raise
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
    # 1. Select Model
    if model_override:
        primary_model = model_override
    else:
        primary_model = ROLES.get(model_hint, model_hint if model_hint and ":" in model_hint else ANALYSIS_MODEL)
    
    # 2. Assign Token Cap
    token_cap = 1024
    if model_hint == "orchestrator": token_cap = 256
    elif model_hint == "critic": token_cap = 512
    elif model_hint == "developer": token_cap = 2048
    elif model_override: token_cap = 2048 # Assume higher cap for user-selected models

    start_time = time.time()
    
    # Extract custom system prompt
    custom_system = None
    if chat_history and chat_history[0].get("role") == "system":
        custom_system = chat_history[0]["content"]
    
    # Use global prompt if none provided
    prompt = f"{custom_system or SYSTEM_PROMPT}\n\n"
    for msg in chat_history:
        if msg["role"] != "system":
            prompt += f"{msg['role'].upper()}: {msg['content']}\n"
    
    prompt += "ASSISTANT: "

    # 3. Fast Cache Check
    cache_key = hashlib.md5((primary_model + prompt).encode()).hexdigest()
    with _cache_lock:
        if cache_key in _cache:
            log(f"⚡ Cache Hit ({primary_model})")
            return _cache[cache_key]["response"]

    # 4. Primary Model Call
    try:
        log(f"🎯 Role [{model_hint or 'default'}] -> Model [{primary_model}]")
        data = call_model(primary_model, prompt, num_predict=token_cap)
        
        resp = data.get("response", "").strip()
        if not resp:
            raise Exception("Empty response from primary model")

        # 5. Token Logging (Phase 3)
        p_tokens = data.get("prompt_eval_count", 0)
        r_tokens = data.get("eval_count", 0)
        elapsed = round(time.time() - start_time, 2)
        log(f"📊 Token usage: {p_tokens} prompt | {r_tokens} completion | {elapsed}s")

        # Cache & Log
        with _cache_lock:
            _cache[cache_key] = {"timestamp": time.time(), "response": resp, "model": primary_model}
        threading.Thread(target=_save_cache, args=("llm",), daemon=True).start()

        if ADAPTIVE_ENABLED:
            record_interaction("relay_bot", prompt[:200], resp, elapsed, primary_model, True)
            update_response_metrics(primary_model, elapsed, True)

        return resp

    except Exception as e:
        log(f"⚠️ Primary Fail: {e}")
        # Fast Fallback (v4.0 uses Fast Model as fallback)
        fallback_model = ROLES["researcher"] if primary_model != ROLES["researcher"] else ROLES["orchestrator"]
        try:
            log(f"🔄 Quick Fallback -> {fallback_model}")
            data = call_model(fallback_model, prompt, num_predict=token_cap)
            return data.get("response", "").strip()
        except Exception as e2:
            log(f"🚨 Critical LLM Failure: {e2}")
            return "⚠️ Relay Intelligence offline. Check Ollama."


# ==========================================
# EMBEDDINGS (Cached)
# ==========================================
_embed_lock = threading.Lock()
_embed_cache = {}

def get_embeddings(text):
    """
    Get vector embeddings for a string using Ollama with local caching and persistence.
    """
    # 1. Fast Cache Lookup
    with _embed_lock:
        if text in _embed_cache:
            return _embed_cache[text]

    try:
        response = requests.post(
            OLLAMA_EMBED_URL, # Use constant
            json={
                "model": EMBED_MODEL,
                "prompt": text,
                "keep_alive": "5m" # Longer for embeddings
            },
            timeout=30
        )
        if response.status_code == 200:
            embedding = response.json().get("embedding")
            
            if embedding:
                # 2. Save to Cache
                with _embed_lock:
                    _embed_cache[text] = embedding
                
                # 3. Async Save (Limit frequency for performance)
                if len(_embed_cache) % 10 == 0:
                    threading.Thread(target=_save_cache, args=("embed",), daemon=True).start()
                    
                return embedding
    except Exception as e:
        log(f"Embedding error: {e}")
    return None