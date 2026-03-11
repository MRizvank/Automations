# agents/system_monitor.py
# System Monitor Agent — Real-time health, performance, and adaptive response

import os
import json
import time
import psutil
import requests
import threading
from datetime import datetime
from core.logger import log

# ==========================================
# CONSTANTS
# ==========================================

MONITOR_DATA_DIR = os.path.join("data", "monitor")
HEALTH_LOG_FILE = os.path.join(MONITOR_DATA_DIR, "health_history.json")
LEARNING_LOG_FILE = os.path.join(MONITOR_DATA_DIR, "learning_log.json")
OLLAMA_URL = "http://localhost:11434"

os.makedirs(MONITOR_DATA_DIR, exist_ok=True)

# Cached status to avoid re-probing on every LLM call
_cached_status = None
_cached_status_time = 0
CACHE_TTL = 30  # seconds


# ==========================================
# SYSTEM SNAPSHOT
# ==========================================

def get_system_snapshot(full=False):
    """Capture a system health snapshot.
    full=False: fast mode (no network check, non-blocking CPU)
    full=True:  thorough mode (network check, 1s CPU sample)
    """
    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": psutil.cpu_percent(interval=1 if full else 0),
        "memory": {
            "total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
            "available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
            "percent": psutil.virtual_memory().percent
        },
        "disk": {
            "total_gb": round(psutil.disk_usage('/').total / (1024**3), 2),
            "used_gb": round(psutil.disk_usage('/').used / (1024**3), 2),
            "free_gb": round(psutil.disk_usage('/').free / (1024**3), 2),
            "percent": psutil.disk_usage('/').percent
        },
        "python_processes": 0,
        "ollama_status": "unknown",
        "ollama_models_loaded": [],
        "network_ok": True,  # Assume OK in fast mode
    }

    # Count python processes
    try:
        for proc in psutil.process_iter(['name']):
            if 'python' in proc.info['name'].lower():
                snapshot["python_processes"] += 1
    except:
        pass

    # Check Ollama
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if resp.status_code == 200:
            snapshot["ollama_status"] = "running"
            models = resp.json().get("models", [])
            snapshot["ollama_models_loaded"] = [m.get("name") for m in models]
    except:
        snapshot["ollama_status"] = "offline"

    # Network check — only in full mode (background monitor)
    if full:
        try:
            requests.get("https://www.google.com", timeout=5)
            snapshot["network_ok"] = True
        except:
            snapshot["network_ok"] = False

    return snapshot


# ==========================================
# PERFORMANCE SCORING
# ==========================================

def calculate_health_score(snapshot):
    """
    Calculate a 0-100 health score based on system resources.
    This score drives adaptive behavior across all agents.
    """
    score = 100

    # CPU penalty (high usage = slower LLM)
    cpu = snapshot["cpu_percent"]
    if cpu > 90:
        score -= 30
    elif cpu > 70:
        score -= 15
    elif cpu > 50:
        score -= 5

    # Memory penalty
    mem = snapshot["memory"]["percent"]
    if mem > 90:
        score -= 30
    elif mem > 75:
        score -= 15
    elif mem > 60:
        score -= 5

    # Disk penalty
    disk = snapshot["disk"]["percent"]
    if disk > 95:
        score -= 20
    elif disk > 85:
        score -= 10

    # Ollama offline = critical
    if snapshot["ollama_status"] != "running":
        score -= 25

    return max(0, score)


def get_performance_tier(score):
    """
    Translate health score into an actionable performance tier.
    Agents use this to adapt their behavior.
    """
    if score >= 80:
        return "optimal"      # Full speed, all features
    elif score >= 60:
        return "moderate"     # Reduce concurrency, use lighter models
    elif score >= 40:
        return "degraded"     # Minimal LLM usage, queue tasks
    else:
        return "critical"     # Emergency mode, stop non-essential tasks


# ==========================================
# ADAPTIVE RECOMMENDATIONS
# ==========================================

def get_adaptive_config(score):
    """
    Returns dynamic configuration based on current system health.
    All agents should consult this before heavy operations.
    """
    tier = get_performance_tier(score)

    configs = {
        "optimal": {
            "tier": "optimal",
            "max_concurrent_llm": 2,
            "preferred_model": "qwen2.5:7b-instruct-q4_K_M",
            "fallback_model": "llama3.2:3b",
            "num_predict": 400,
            "timeout": 180,
            "crawl_concurrency": 3,
            "enable_web_search": True,
            "enable_learning": True,
        },
        "moderate": {
            "tier": "moderate",
            "max_concurrent_llm": 1,
            "preferred_model": "qwen2.5:7b-instruct-q4_K_M",
            "fallback_model": "llama3.2:1b",
            "num_predict": 300,
            "timeout": 120,
            "crawl_concurrency": 2,
            "enable_web_search": True,
            "enable_learning": True,
        },
        "degraded": {
            "tier": "degraded",
            "max_concurrent_llm": 1,
            "preferred_model": "llama3.2:3b",
            "fallback_model": "llama3.2:1b",
            "num_predict": 200,
            "timeout": 60,
            "crawl_concurrency": 1,
            "enable_web_search": False,
            "enable_learning": False,
        },
        "critical": {
            "tier": "critical",
            "max_concurrent_llm": 0,
            "preferred_model": "llama3.2:1b",
            "fallback_model": None,
            "num_predict": 100,
            "timeout": 30,
            "crawl_concurrency": 0,
            "enable_web_search": False,
            "enable_learning": False,
        },
    }

    return configs.get(tier, configs["moderate"])


# ==========================================
# HEALTH HISTORY & LEARNING
# ==========================================

def save_health_snapshot(snapshot, score):
    """Save snapshot to history for trend analysis and learning."""
    entry = {
        "timestamp": snapshot["timestamp"],
        "score": score,
        "tier": get_performance_tier(score),
        "cpu": snapshot["cpu_percent"],
        "memory_percent": snapshot["memory"]["percent"],
        "ollama": snapshot["ollama_status"],
        "python_procs": snapshot["python_processes"],
    }

    history = []
    if os.path.exists(HEALTH_LOG_FILE):
        try:
            with open(HEALTH_LOG_FILE, "r") as f:
                history = json.load(f)
        except:
            history = []

    history.append(entry)
    # Keep last 500 entries (rolling window for learning)
    history = history[-500:]

    with open(HEALTH_LOG_FILE, "w") as f:
        json.dump(history, f, indent=2)

    return entry


def get_health_trends():
    """Analyze recent health trends for self-learning."""
    if not os.path.exists(HEALTH_LOG_FILE):
        return {"trend": "unknown", "avg_score": 0, "samples": 0}

    try:
        with open(HEALTH_LOG_FILE, "r") as f:
            history = json.load(f)
    except:
        return {"trend": "unknown", "avg_score": 0, "samples": 0}

    if len(history) < 2:
        return {"trend": "insufficient_data", "avg_score": 0, "samples": len(history)}

    # Last 20 samples
    recent = history[-20:]
    scores = [h["score"] for h in recent]
    avg = sum(scores) / len(scores)

    # Trend direction
    first_half = scores[:len(scores)//2]
    second_half = scores[len(scores)//2:]
    first_avg = sum(first_half) / len(first_half) if first_half else 0
    second_avg = sum(second_half) / len(second_half) if second_half else 0

    if second_avg > first_avg + 5:
        trend = "improving"
    elif second_avg < first_avg - 5:
        trend = "degrading"
    else:
        trend = "stable"

    return {
        "trend": trend,
        "avg_score": round(avg, 1),
        "samples": len(history),
        "recent_scores": scores[-5:],
        "recommendation": _trend_recommendation(trend, avg)
    }


def _trend_recommendation(trend, avg_score):
    """Generate actionable recommendation from trends."""
    if trend == "degrading" and avg_score < 60:
        return "System health is declining. Consider stopping non-essential tasks and checking for memory leaks."
    elif trend == "degrading":
        return "Mild degradation detected. Monitor closely."
    elif trend == "improving":
        return "System recovering well. Safe to resume full operations."
    else:
        return "System stable. No action needed."


# ==========================================
# LEARNING LOG (Self-Improvement Records)
# ==========================================

def log_learning_event(event_type, details):
    """Record a learning event for self-improvement tracking."""
    events = []
    if os.path.exists(LEARNING_LOG_FILE):
        try:
            with open(LEARNING_LOG_FILE, "r") as f:
                events = json.load(f)
        except:
            events = []

    events.append({
        "timestamp": datetime.now().isoformat(),
        "type": event_type,
        "details": details
    })
    events = events[-200:]  # Keep last 200 events

    with open(LEARNING_LOG_FILE, "w") as f:
        json.dump(events, f, indent=2)


# ==========================================
# PUBLIC API — Quick Status
# ==========================================

def quick_status():
    """Fast cached status check for bot commands and other agents.
    Returns cached result if less than CACHE_TTL seconds old."""
    global _cached_status, _cached_status_time

    now = time.time()
    if _cached_status and (now - _cached_status_time) < CACHE_TTL:
        return _cached_status

    snapshot = get_system_snapshot(full=False)  # Fast mode
    score = calculate_health_score(snapshot)
    tier = get_performance_tier(score)
    config = get_adaptive_config(score)

    result = {
        "score": score,
        "tier": tier,
        "cpu": snapshot["cpu_percent"],
        "memory_percent": snapshot["memory"]["percent"],
        "memory_available_gb": snapshot["memory"]["available_gb"],
        "disk_percent": snapshot["disk"]["percent"],
        "ollama": snapshot["ollama_status"],
        "models": snapshot["ollama_models_loaded"],
        "python_processes": snapshot["python_processes"],
        "network": snapshot["network_ok"],
        "config": config,
    }

    _cached_status = result
    _cached_status_time = now
    return result


def full_diagnostic():
    """
    Complete system diagnostic with health trends and recommendations.
    Used for detailed reporting and background monitoring.
    """
    snapshot = get_system_snapshot(full=True)  # Thorough mode
    score = calculate_health_score(snapshot)
    save_health_snapshot(snapshot, score)
    trends = get_health_trends()
    config = get_adaptive_config(score)

    # Also update the cache so quick_status benefits
    global _cached_status, _cached_status_time
    _cached_status = {
        "score": score,
        "tier": get_performance_tier(score),
        "cpu": snapshot["cpu_percent"],
        "memory_percent": snapshot["memory"]["percent"],
        "memory_available_gb": snapshot["memory"]["available_gb"],
        "disk_percent": snapshot["disk"]["percent"],
        "ollama": snapshot["ollama_status"],
        "models": snapshot["ollama_models_loaded"],
        "python_processes": snapshot["python_processes"],
        "network": snapshot["network_ok"],
        "config": config,
    }
    _cached_status_time = time.time()

    return {
        "snapshot": snapshot,
        "score": score,
        "tier": get_performance_tier(score),
        "trends": trends,
        "adaptive_config": config,
    }


def format_status_message(status=None):
    """Format a human-readable status message for Telegram."""
    if status is None:
        status = quick_status()

    tier_emoji = {
        "optimal": "🟢",
        "moderate": "🟡",
        "degraded": "🟠",
        "critical": "🔴"
    }

    emoji = tier_emoji.get(status["tier"], "⚪")

    msg = (
        f"{emoji} *System Health: {status['score']}/100 ({status['tier'].upper()})*\n\n"
        f"🖥 CPU: {status['cpu']}%\n"
        f"🧠 Memory: {status['memory_percent']}% "
        f"({status['memory_available_gb']}GB free)\n"
        f"💾 Disk: {status['disk_percent']}%\n"
        f"🤖 Ollama: {status['ollama']}\n"
        f"🐍 Python Processes: {status['python_processes']}\n"
        f"🌐 Network: {'✅' if status['network'] else '❌'}\n"
        f"📊 Models: {', '.join(status['models'][:3]) if status['models'] else 'None loaded'}\n\n"
        f"⚙️ Adaptive Config: {status['config']['tier']}\n"
        f"  LLM Concurrency: {status['config']['max_concurrent_llm']}\n"
        f"  Model: {status['config']['preferred_model']}\n"
        f"  Token Limit: {status['config']['num_predict']}"
    )
    return msg


# ==========================================
# BACKGROUND MONITOR THREAD
# ==========================================

_monitor_thread = None
_monitor_running = False

def _monitor_loop(interval=60, alert_callback=None):
    """Background monitoring loop."""
    global _monitor_running
    _monitor_running = True
    # Removed generic start log as it's handled by the router/caller

    last_tier = None

    while _monitor_running:
        try:
            diag = full_diagnostic()
            tier = diag["tier"]
            score = diag["score"]

            # Alert on tier change
            if last_tier and tier != last_tier:
                change_msg = f"⚡ System tier changed: {last_tier} → {tier} (Score: {score})"
                log(change_msg)
                log_learning_event("tier_change", {
                    "from": last_tier,
                    "to": tier,
                    "score": score
                })
                if alert_callback:
                    alert_callback(change_msg)

            last_tier = tier

            # Log critical states
            if tier == "critical":
                log(f"🔴 CRITICAL: System health at {score}/100")
                log_learning_event("critical_alert", {
                    "score": score,
                    "cpu": diag["snapshot"]["cpu_percent"],
                    "memory": diag["snapshot"]["memory"]["percent"]
                })

        except Exception as e:
            log(f"Monitor error: {e}")

        time.sleep(interval)


def start_monitor(interval=60, alert_callback=None):
    """Start background system monitoring."""
    global _monitor_thread, _monitor_running
    if _monitor_running:
        log("Monitor already running.")
        return

    _monitor_thread = threading.Thread(
        target=_monitor_loop,
        args=(interval, alert_callback),
        daemon=True
    )
    _monitor_thread.start()


def stop_monitor():
    """Stop the background monitor."""
    global _monitor_running
    _monitor_running = False
    log("🔍 System Monitor Agent stopped.")
