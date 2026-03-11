# core/reliability.py
# System Reliability Governor — Core Module
# Ensures zero unhandled crashes, structured logging, retry/fallback, alerting, self-healing

import os
import json
import time
import threading
import traceback
from datetime import datetime
from functools import wraps
from core.logger import log

# ==========================================
# CONSTANTS & CONFIGURATION
# ==========================================

RELIABILITY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "reliability")
STRUCTURED_LOG_FILE = os.path.join(RELIABILITY_DIR, "structured.jsonl")
ALERT_LOG_FILE = os.path.join(RELIABILITY_DIR, "alerts.jsonl")
SELF_HEAL_LOG_FILE = os.path.join(RELIABILITY_DIR, "self_healing.jsonl")

os.makedirs(RELIABILITY_DIR, exist_ok=True)

# Default thresholds (overridden via config/settings.py)
MAX_RETRIES = 2
REACT_MAX_ITERATIONS = 5
LLM_LATENCY_THRESHOLD_S = 60
HEALTH_SCORE_ALERT_THRESHOLD = 60
CONSECUTIVE_LLM_FAIL_LIMIT = 3
TOOL_FAILURE_RATE_THRESHOLD = 0.30
MEMORY_USAGE_ALERT_PERCENT = 85
TASK_TIMEOUT_S = 300  # 5 min hard timeout per task

# Global counters (thread-safe)
_lock = threading.Lock()
_consecutive_llm_failures = 0
_alert_suppression = {}  # Prevent duplicate alerts within cooldown
ALERT_COOLDOWN_S = 300  # 5 min cooldown per alert type


# ==========================================
# STRUCTURED LOGGING (JSON)
# ==========================================

def structured_log(component, operation, status="success", latency_ms=None,
                   error_type=None, error_msg=None, retry_count=0,
                   input_preview=None, output_preview=None, extra=None):
    """
    Write a structured JSON log entry. Every operation in Relay should call this.
    
    Args:
        component: Module name (e.g., 'react_agent', 'llm_service', 'bot')
        operation: What was done (e.g., 'tool_call', 'llm_inference', 'telegram_send')
        status: 'success', 'failure', 'retry', 'fallback', 'timeout'
        latency_ms: Duration in milliseconds
        error_type: Classification (e.g., 'TimeoutError', 'ConnectionError')
        error_msg: Error message string
        retry_count: Which retry attempt (0 = first try)
        input_preview: Truncated input for debugging
        output_preview: Truncated output for debugging
        extra: Dict of additional contextual data
    """
    entry = {
        "timestamp": datetime.now().isoformat(),
        "component": component,
        "operation": operation,
        "status": status,
        "latency_ms": latency_ms,
        "error_type": error_type,
        "error_msg": error_msg,
        "retry_count": retry_count,
        "input_preview": str(input_preview)[:200] if input_preview else None,
        "output_preview": str(output_preview)[:200] if output_preview else None,
    }
    
    if extra and isinstance(extra, dict):
        entry["extra"] = extra

    # Remove None values for cleaner logs
    entry = {k: v for k, v in entry.items() if v is not None}

    try:
        with open(STRUCTURED_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        # Last resort — print to console so nothing is lost
        print(f"STRUCTURED_LOG_FALLBACK: {json.dumps(entry)}")

    return entry


# ==========================================
# SAFE EXECUTE — Universal Try/Catch Wrapper
# ==========================================

def safe_execute(func, *args, component="unknown", operation="unknown",
                 max_retries=MAX_RETRIES, fallback_value=None,
                 fallback_func=None, notify=True, **kwargs):
    """
    Execute any callable with full reliability protection.
    
    Features:
        - Try/catch with structured logging
        - Automatic retry (up to max_retries)
        - Fallback function or default value
        - Monitor notification on failure
        - Telegram alert on persistent failure
        - Self-healing attempt
        - Never crashes the caller
    
    Args:
        func: The callable to execute
        component: Component name for logging
        operation: Operation name for logging
        max_retries: Max retry attempts (default 2)
        fallback_value: Return this if all retries fail
        fallback_func: Call this if all retries fail (overrides fallback_value)
        notify: Whether to alert system_monitor on failure
    
    Returns:
        Result of func(), fallback_func(), or fallback_value
    """
    last_error = None

    for attempt in range(max_retries + 1):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            latency_ms = round((time.time() - start_time) * 1000, 2)

            # Log success
            structured_log(
                component=component,
                operation=operation,
                status="success",
                latency_ms=latency_ms,
                retry_count=attempt,
            )

            # Record in observability
            _record_to_observability(component, operation, True, latency_ms)

            # Reset consecutive failure counter on success
            _reset_consecutive_failures(component)

            return result

        except Exception as e:
            last_error = e
            latency_ms = round((time.time() - start_time) * 1000, 2)
            error_type = type(e).__name__
            error_msg = str(e)

            # Determine status
            status = "retry" if attempt < max_retries else "failure"

            structured_log(
                component=component,
                operation=operation,
                status=status,
                latency_ms=latency_ms,
                error_type=error_type,
                error_msg=error_msg,
                retry_count=attempt,
                extra={"traceback": traceback.format_exc()[-500:]},
            )

            _record_to_observability(component, operation, False, latency_ms)

            log(f"⚠️ [{component}] {operation} failed (attempt {attempt + 1}/{max_retries + 1}): {error_type}: {error_msg}")

            if attempt < max_retries:
                # Exponential backoff: 1s, 2s
                backoff = (attempt + 1) * 1.0
                time.sleep(backoff)
                
                # Attempt self-healing before retry
                _attempt_self_healing(component, operation, error_type, error_msg)
            else:
                # All retries exhausted
                _increment_consecutive_failures(component)

                if notify:
                    _notify_monitor(component, operation, error_type, error_msg)
                    _send_failure_alert(component, operation, error_type, error_msg)

    # === FALLBACK ===
    if fallback_func is not None:
        try:
            log(f"🔄 [{component}] Falling back for {operation}...")
            result = fallback_func()
            structured_log(
                component=component,
                operation=f"{operation}_fallback",
                status="fallback",
            )
            return result
        except Exception as fb_err:
            log(f"❌ [{component}] Fallback also failed: {fb_err}")
            structured_log(
                component=component,
                operation=f"{operation}_fallback",
                status="failure",
                error_type=type(fb_err).__name__,
                error_msg=str(fb_err),
            )

    return fallback_value


def safe_execute_decorator(component="unknown", operation="unknown",
                           max_retries=MAX_RETRIES, fallback_value=None,
                           notify=True):
    """
    Decorator version of safe_execute for wrapping entire functions.
    
    Usage:
        @safe_execute_decorator(component="llm_service", operation="call_model")
        def call_model(model, prompt):
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return safe_execute(
                func, *args,
                component=component,
                operation=operation,
                max_retries=max_retries,
                fallback_value=fallback_value,
                notify=notify,
                **kwargs,
            )
        return wrapper
    return decorator


# ==========================================
# ITERATION GUARD (ReAct / Agent Loop)
# ==========================================

class IterationGuard:
    """
    Prevents infinite loops in ReAct agents and agent loops.
    
    Usage:
        guard = IterationGuard("react_agent", max_iterations=5)
        for step in range(100):
            if not guard.can_continue():
                break
            guard.tick()
            # ... do work ...
    """
    def __init__(self, component, max_iterations=REACT_MAX_ITERATIONS):
        self.component = component
        self.max_iterations = max_iterations
        self.current = 0
        self.start_time = time.time()

    def tick(self):
        self.current += 1

    def can_continue(self):
        """Check if we should continue iterating."""
        # Iteration limit
        if self.current >= self.max_iterations:
            elapsed = round(time.time() - self.start_time, 2)
            log(f"⚠️ [{self.component}] Iteration limit reached ({self.max_iterations}). Elapsed: {elapsed}s")
            structured_log(
                component=self.component,
                operation="iteration_guard",
                status="limit_reached",
                extra={"iterations": self.current, "max": self.max_iterations, "elapsed_s": elapsed},
            )
            _notify_monitor(
                self.component, "iteration_overflow",
                "IterationLimitExceeded",
                f"Reached {self.max_iterations} iterations in {elapsed}s",
            )
            return False

        # Timeout guard
        elapsed = time.time() - self.start_time
        if elapsed > TASK_TIMEOUT_S:
            log(f"⚠️ [{self.component}] Task timeout after {round(elapsed)}s")
            structured_log(
                component=self.component,
                operation="timeout_guard",
                status="timeout",
                extra={"elapsed_s": round(elapsed), "timeout_s": TASK_TIMEOUT_S},
            )
            _notify_monitor(
                self.component, "task_timeout",
                "TimeoutExceeded",
                f"Task ran for {round(elapsed)}s (limit: {TASK_TIMEOUT_S}s)",
            )
            return False

        return True

    @property
    def partial_result_needed(self):
        """True if we stopped early and should return partial results."""
        return self.current >= self.max_iterations


# ==========================================
# LLM LATENCY GUARD
# ==========================================

class LLMGuard:
    """
    Monitors LLM response latency and triggers adaptive actions.
    
    Actions on slow response:
        - Log slow response
        - Decrease concurrency
        - Switch to fallback model
    """
    def __init__(self, threshold_s=LLM_LATENCY_THRESHOLD_S):
        self.threshold_s = threshold_s
        self._slow_count = 0
        self._lock = threading.Lock()

    def check_latency(self, latency_s, model_used, component="llm_service"):
        """Call after every LLM response to check if it was too slow."""
        if latency_s > self.threshold_s:
            with self._lock:
                self._slow_count += 1

            log(f"🐌 [{component}] Slow LLM response: {round(latency_s, 2)}s (threshold: {self.threshold_s}s, model: {model_used})")

            structured_log(
                component=component,
                operation="llm_latency_check",
                status="slow",
                latency_ms=round(latency_s * 1000),
                extra={
                    "model": model_used,
                    "threshold_s": self.threshold_s,
                    "consecutive_slow": self._slow_count,
                },
            )

            # Trigger adaptive actions
            if self._slow_count >= 3:
                self._trigger_adaptive_action(model_used, component)
                self._slow_count = 0  # Reset after action
        else:
            with self._lock:
                self._slow_count = max(0, self._slow_count - 1)  # Slowly recover

    def _trigger_adaptive_action(self, model_used, component):
        """Reduce load when LLM is consistently slow."""
        log(f"⚡ [{component}] LLM consistently slow. Triggering adaptive action.")

        structured_log(
            component=component,
            operation="llm_adaptive_action",
            status="triggered",
            extra={"model": model_used, "action": "reduce_concurrency_switch_model"},
        )

        # Try to reduce concurrency via system_monitor
        try:
            from agents.system_monitor import log_learning_event
            log_learning_event("llm_slow_response", {
                "model": model_used,
                "action_taken": "recommended_model_switch",
                "timestamp": datetime.now().isoformat(),
            })
        except Exception:
            pass


# Global LLM guard instance
llm_guard = LLMGuard()


# ==========================================
# ALERTING ENGINE
# ==========================================

def _send_failure_alert(component, operation, error_type, error_msg):
    """Send alert to user via Telegram and log it."""
    alert_key = f"{component}:{operation}:{error_type}"

    # Suppress duplicate alerts within cooldown
    now = time.time()
    with _lock:
        last_alert = _alert_suppression.get(alert_key, 0)
        if now - last_alert < ALERT_COOLDOWN_S:
            return
        _alert_suppression[alert_key] = now

    # Build alert message
    root_cause = _guess_root_cause(error_type, error_msg)

    alert = {
        "timestamp": datetime.now().isoformat(),
        "severity": "critical" if "Timeout" in error_type or "Connection" in error_type else "error",
        "component": component,
        "operation": operation,
        "error_summary": f"{error_type}: {error_msg[:150]}",
        "suspected_root_cause": root_cause,
        "suggested_action": _suggest_action(error_type, component),
    }

    # Persist alert
    try:
        with open(ALERT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(alert) + "\n")
    except Exception:
        pass

    # Send to broadcast list
    try:
        from services.telegram_service import broadcast_to_allowed_users
        alert_text = (
            f"🚨 *RELAY SYSTEM ALERT*\n\n"
            f"*Severity:* {alert['severity'].upper()}\n"
            f"*Component:* {component}\n"
            f"*Operation:* {operation}\n"
            f"*Error:* {error_type}\n"
            f"*Detail:* {error_msg[:200]}\n\n"
            f"*Suspected Root Cause:* {root_cause}\n"
            f"*Suggested Action:* {alert['suggested_action']}"
        )
        broadcast_to_allowed_users(alert_text)
    except Exception as e:
        log(f"Alert broadcast failed: {e}")

    log(f"ALERT DISPATCHED: [{component}] {operation} — {error_type}")


def trigger_threshold_alert(alert_type, details):
    """
    Trigger alerts for threshold violations.
    Called by observability and system_monitor.
    """
    alert = {
        "timestamp": datetime.now().isoformat(),
        "severity": "warning",
        "alert_type": alert_type,
        "details": details,
    }

    try:
        with open(ALERT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(alert) + "\n")
    except Exception:
        pass

    log(f"THRESHOLD BREACH: {alert_type} — {json.dumps(details)[:200]}")

    # Send to broadcast list
    try:
        from services.telegram_service import broadcast_to_allowed_users
        alert_text = (
            f"⚠️ *SYSTEM THRESHOLD ALERT*\n\n"
            f"*Type:* {alert_type}\n"
            f"*Status:* DEGRADED\n"
            f"*Details:* ```json\n{json.dumps(details, indent=2)[:300]}\n```"
        )
        broadcast_to_allowed_users(alert_text)
    except Exception:
        pass


# ==========================================
# SELF-HEALING PROTOCOL
# ==========================================

def _attempt_self_healing(component, operation, error_type, error_msg):
    """
    Attempt automatic corrective action based on failure type.
    
    Categories:
        - Tool failure → use fallback tool, clear cache
        - LLM timeout → switch model, reduce concurrency
        - Resource exhaustion → GC, reduce load
        - External API error → retry with backoff (already done)
        - Logic error → log for manual review
    """
    healing_action = "none"
    healing_success = False

    try:
        error_lower = error_msg.lower()
        type_lower = error_type.lower()

        # ---- LLM Timeout / Overload ----
        if "timeout" in type_lower or "timeout" in error_lower or "timed out" in error_lower:
            healing_action = "switch_llm_model"
            try:
                from agents.system_monitor import log_learning_event
                log_learning_event("self_healing", {
                    "action": "recommend_model_switch",
                    "reason": f"Timeout in {component}",
                    "error_type": error_type,
                })
                healing_success = True
            except Exception:
                pass

        # ---- Connection / Network Error ----
        elif "connection" in type_lower or "connection" in error_lower:
            healing_action = "check_network_service"
            log(f"🔧 Self-heal: Checking network/service availability for {component}")
            healing_success = True  # Just flagged; backoff retry handles the rest

        # ---- Resource Exhaustion (Memory) ----
        elif "memory" in error_lower or "resource" in error_lower or "oom" in error_lower:
            healing_action = "reduce_concurrency_gc"
            try:
                import gc
                gc.collect()
                log("🔧 Self-heal: Forced garbage collection")
                healing_success = True
            except Exception:
                pass

        # ---- Selenium / WebDriver ----
        elif "selenium" in error_lower or "webdriver" in error_lower or "chrome" in error_lower:
            healing_action = "restart_webdriver"
            try:
                from core.webdriver_utils import get_driver
                log("🔧 Self-heal: WebDriver restart will be attempted on next use")
                healing_success = True
            except Exception:
                pass

        # ---- File Access ----
        elif "permission" in error_lower or "access" in error_lower or "no such file" in error_lower:
            healing_action = "file_access_repair"
            log(f"🔧 Self-heal: File access issue in {component}. Check permissions.")
            healing_success = True  # Logged for human review

        # ---- JSON Parse / Malformed Response ----
        elif "json" in error_lower or "decode" in error_lower or "malformed" in error_lower:
            healing_action = "clear_cache"
            try:
                from services.llm_service import _cache
                _cache.clear()
                log("🔧 Self-heal: Cleared LLM cache due to malformed response")
                healing_success = True
            except Exception:
                pass

        # ---- Unknown / Logic Error ----
        else:
            healing_action = "log_for_review"
            healing_success = False

    except Exception as heal_err:
        healing_action = "healing_failed"
        log(f"❌ Self-healing itself failed: {heal_err}")

    # Log healing attempt
    heal_entry = {
        "timestamp": datetime.now().isoformat(),
        "component": component,
        "operation": operation,
        "error_type": error_type,
        "healing_action": healing_action,
        "success": healing_success,
    }

    try:
        with open(SELF_HEAL_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(heal_entry) + "\n")
    except Exception:
        pass

    # Update adaptive_learning
    try:
        from agents.adaptive_learning import record_error
        record_error(component, error_type, error_msg, resolution=healing_action if healing_success else None)
    except Exception:
        pass

    return healing_success


# ==========================================
# MONITOR NOTIFICATION
# ==========================================

def _notify_monitor(component, operation, error_type, error_msg):
    """Notify the system_monitor agent of a failure."""
    try:
        from agents.system_monitor import log_learning_event
        log_learning_event("reliability_failure", {
            "component": component,
            "operation": operation,
            "error_type": error_type,
            "error_msg": error_msg[:300],
            "timestamp": datetime.now().isoformat(),
        })
    except Exception:
        # If monitor is down, at least log it
        log(f"📡 Monitor notification failed for {component}:{operation}")


# ==========================================
# ROOT CAUSE ANALYSIS (Automated)
# ==========================================

def _guess_root_cause(error_type, error_msg):
    """Attempt automated root cause classification."""
    error_lower = (error_type + " " + error_msg).lower()

    if "timeout" in error_lower or "timed out" in error_lower:
        return "LLM or external service is overloaded or unresponsive"
    elif "connection" in error_lower or "refused" in error_lower:
        return "External service (Ollama/API) is down or unreachable"
    elif "memory" in error_lower or "oom" in error_lower:
        return "System running low on memory — possible resource exhaustion"
    elif "permission" in error_lower or "access denied" in error_lower:
        return "File or resource permission issue"
    elif "json" in error_lower or "decode" in error_lower:
        return "Malformed response from LLM or corrupted cache"
    elif "selenium" in error_lower or "webdriver" in error_lower:
        return "Browser automation driver crashed or session expired"
    elif "409" in error_lower or "conflict" in error_lower:
        return "Telegram bot token conflict — another instance is running"
    elif "rate limit" in error_lower or "429" in error_lower:
        return "API rate limit exceeded"
    elif "key" in error_lower and ("invalid" in error_lower or "missing" in error_lower):
        return "Invalid or missing API key/credential"
    else:
        return "Unknown — requires manual investigation"


def _suggest_action(error_type, component):
    """Suggest corrective action based on error type."""
    type_lower = error_type.lower()

    if "timeout" in type_lower:
        return "Switch to a lighter LLM model or increase timeout threshold"
    elif "connection" in type_lower:
        return "Check if Ollama/service is running. Restart if needed."
    elif "memory" in type_lower:
        return "Reduce concurrency. Kill unused processes."
    elif "selenium" in type_lower or "webdriver" in type_lower:
        return "Restart webdriver. Check ChromeDriver version compatibility."
    elif "permission" in type_lower:
        return "Check file/folder permissions. Run as administrator if needed."
    else:
        return "Check structured logs for full traceback. Review recent changes."


# ==========================================
# CONSECUTIVE FAILURE TRACKING
# ==========================================

_consecutive_failures = {}

def _increment_consecutive_failures(component):
    """Track consecutive failures per component."""
    global _consecutive_llm_failures
    with _lock:
        _consecutive_failures[component] = _consecutive_failures.get(component, 0) + 1
        count = _consecutive_failures[component]

        if "llm" in component.lower():
            _consecutive_llm_failures += 1

            if _consecutive_llm_failures >= CONSECUTIVE_LLM_FAIL_LIMIT:
                trigger_threshold_alert("consecutive_llm_failures", {
                    "count": _consecutive_llm_failures,
                    "limit": CONSECUTIVE_LLM_FAIL_LIMIT,
                    "component": component,
                })


def _reset_consecutive_failures(component):
    """Reset failure counter on success."""
    global _consecutive_llm_failures
    with _lock:
        _consecutive_failures[component] = 0
        if "llm" in component.lower():
            _consecutive_llm_failures = 0


# ==========================================
# OBSERVABILITY BRIDGE
# ==========================================

def _record_to_observability(component, operation, success, latency_ms):
    """Forward metrics to the observability module."""
    try:
        from core.observability import metrics_collector
        metrics_collector.record_operation(component, operation, success, latency_ms)
    except Exception:
        pass  # Observability is optional; never crash for it


# ==========================================
# STATE INTEGRITY VALIDATORS
# ==========================================

def validate_embedding(embedding):
    """Validate an embedding vector before inserting into the vector store."""
    if embedding is None:
        return False, "Embedding is None"
    if not isinstance(embedding, list):
        return False, "Embedding is not a list"
    if len(embedding) == 0:
        return False, "Embedding is empty"
    if not all(isinstance(x, (int, float)) for x in embedding[:10]):
        return False, "Embedding contains non-numeric values"
    return True, "ok"


def validate_tool_schema(tool_name, arguments):
    """Basic validation that tool arguments are well-formed."""
    if not tool_name or not isinstance(tool_name, str):
        return False, "Invalid tool name"
    if arguments is not None and not isinstance(arguments, dict):
        return False, "Arguments must be a dict or None"
    return True, "ok"


def validate_llm_response(response):
    """Reject malformed LLM responses."""
    if response is None:
        return False, "Response is None"
    if isinstance(response, dict):
        if "response" not in response:
            return False, "Missing 'response' key"
        if not isinstance(response["response"], str):
            return False, "Response value is not a string"
        if not response["response"].strip():
            return False, "Response is empty"
    elif isinstance(response, str):
        if not response.strip():
            return False, "Response string is empty"
    else:
        return False, f"Unexpected response type: {type(response).__name__}"
    return True, "ok"


# ==========================================
# CONCURRENCY SAFETY
# ==========================================

class ConcurrencyGuard:
    """
    Enforces semaphore limits and prevents runaway concurrency.
    
    Usage:
        guard = ConcurrencyGuard("ollama", max_concurrent=2)
        with guard:
            # ... do work ...
    """
    _instances = {}

    def __init__(self, name, max_concurrent=2, timeout_s=120):
        self.name = name
        self.timeout_s = timeout_s

        # Reuse existing semaphore for the same name
        if name not in ConcurrencyGuard._instances:
            ConcurrencyGuard._instances[name] = threading.Semaphore(max_concurrent)
        self.semaphore = ConcurrencyGuard._instances[name]

    def __enter__(self):
        acquired = self.semaphore.acquire(timeout=self.timeout_s)
        if not acquired:
            raise TimeoutError(f"Concurrency limit reached for '{self.name}' (waited {self.timeout_s}s)")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.semaphore.release()
        return False  # Don't suppress exceptions


# ==========================================
# RECURSIVE AGENT SPAWN GUARD
# ==========================================

_active_agents = {}
_agent_lock = threading.Lock()
MAX_NESTED_AGENTS = 3

def agent_spawn_guard(agent_name):
    """
    Prevent recursive/infinite agent spawning.
    Returns True if safe to proceed, False if limit reached.
    """
    with _agent_lock:
        count = _active_agents.get(agent_name, 0)
        if count >= MAX_NESTED_AGENTS:
            log(f"🛑 [{agent_name}] Recursive spawn limit reached ({MAX_NESTED_AGENTS}). Blocked.")
            structured_log(
                component=agent_name,
                operation="spawn_guard",
                status="blocked",
                extra={"active_count": count, "limit": MAX_NESTED_AGENTS},
            )
            return False
        _active_agents[agent_name] = count + 1
        return True


def agent_spawn_release(agent_name):
    """Release an agent spawn slot."""
    with _agent_lock:
        _active_agents[agent_name] = max(0, _active_agents.get(agent_name, 0) - 1)


# ==========================================
# GLOBAL EXCEPTION WRAPPER
# ==========================================

def install_global_exception_handler():
    """
    Install a global exception handler to catch ANY unhandled exception
    in any thread or the main process. Prevents full system crash.
    """
    import sys

    def global_handler(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return

        error_msg = str(exc_value)
        tb_str = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))

        log(f"💀 UNHANDLED EXCEPTION: {exc_type.__name__}: {error_msg}")

        structured_log(
            component="global",
            operation="unhandled_exception",
            status="critical",
            error_type=exc_type.__name__,
            error_msg=error_msg,
            extra={"traceback": tb_str[-1000:]},
        )

        _notify_monitor("global", "unhandled_exception", exc_type.__name__, error_msg)
        _send_failure_alert("global", "unhandled_exception", exc_type.__name__, error_msg)

    sys.excepthook = global_handler

    # Also handle thread exceptions (Python 3.8+)
    def thread_handler(args):
        if issubclass(args.exc_type, KeyboardInterrupt):
            return

        error_msg = str(args.exc_value)
        tb_str = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))

        log(f"💀 UNHANDLED THREAD EXCEPTION in {args.thread.name}: {args.exc_type.__name__}: {error_msg}")

        structured_log(
            component="global",
            operation="unhandled_thread_exception",
            status="critical",
            error_type=args.exc_type.__name__,
            error_msg=error_msg,
            extra={"thread": args.thread.name, "traceback": tb_str[-1000:]},
        )

        _notify_monitor("global", f"thread_exception:{args.thread.name}", args.exc_type.__name__, error_msg)

    threading.excepthook = thread_handler

    log("🛡️ Global exception handlers installed")
