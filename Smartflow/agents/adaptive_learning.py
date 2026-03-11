# agents/adaptive_learning.py
# Shared Adaptive Learning Framework — Self-learning & improvement for all agents

import os
import json
import time
from datetime import datetime
from core.logger import log

# ==========================================
# PATHS
# ==========================================

LEARNING_DIR = os.path.join("data", "learning")
INTERACTION_LOG = os.path.join(LEARNING_DIR, "interactions.jsonl")
PATTERNS_FILE = os.path.join(LEARNING_DIR, "learned_patterns.json")
PROMPT_TUNING_FILE = os.path.join(LEARNING_DIR, "prompt_tuning.json")
ERROR_MEMORY_FILE = os.path.join(LEARNING_DIR, "error_memory.json")
RESPONSE_METRICS_FILE = os.path.join(LEARNING_DIR, "response_metrics.json")

os.makedirs(LEARNING_DIR, exist_ok=True)


# ==========================================
# INTERACTION TRACKING
# ==========================================

def record_interaction(agent_name, query, response, latency_s, model_used, success=True):
    """
    Record every agent interaction for pattern learning.
    This is the RAW data from which all learning derives.
    """
    entry = {
        "timestamp": datetime.now().isoformat(),
        "agent": agent_name,
        "query_preview": query[:200] if query else "",
        "response_length": len(response) if response else 0,
        "latency_s": round(latency_s, 2),
        "model": model_used,
        "success": success,
    }

    try:
        with open(INTERACTION_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:
        log(f"Learning record error: {e}")


# ==========================================
# ERROR MEMORY — Learn from failures
# ==========================================

def record_error(agent_name, error_type, context, resolution=None):
    """
    Store errors with context so agents can avoid repeating mistakes.
    """
    errors = _load_json(ERROR_MEMORY_FILE, [])

    errors.append({
        "timestamp": datetime.now().isoformat(),
        "agent": agent_name,
        "error_type": error_type,
        "context": context[:500],
        "resolution": resolution,
        "frequency": 1
    })

    # Deduplicate and count frequency
    error_map = {}
    for err in errors:
        key = f"{err['agent']}:{err['error_type']}"
        if key in error_map:
            error_map[key]["frequency"] += 1
            error_map[key]["last_seen"] = err["timestamp"]
            if err.get("resolution"):
                error_map[key]["resolution"] = err["resolution"]
        else:
            error_map[key] = err

    merged = list(error_map.values())
    _save_json(ERROR_MEMORY_FILE, merged[-100:])  # Keep last 100 unique errors


def get_known_errors(agent_name=None):
    """Retrieve known errors, optionally filtered by agent."""
    errors = _load_json(ERROR_MEMORY_FILE, [])
    if agent_name:
        return [e for e in errors if e["agent"] == agent_name]
    return errors


def get_frequent_errors(min_frequency=3):
    """Get errors that keep happening — priority for self-improvement."""
    errors = _load_json(ERROR_MEMORY_FILE, [])
    return [e for e in errors if e.get("frequency", 1) >= min_frequency]


# ==========================================
# RESPONSE METRICS — Track speed & quality
# ==========================================

def update_response_metrics(model_name, latency_s, success):
    """Track per-model performance metrics for smart routing."""
    metrics = _load_json(RESPONSE_METRICS_FILE, {})

    if model_name not in metrics:
        metrics[model_name] = {
            "total_calls": 0,
            "total_latency": 0,
            "success_count": 0,
            "fail_count": 0,
            "avg_latency": 0,
            "success_rate": 1.0,
            "last_used": None,
        }

    m = metrics[model_name]
    m["total_calls"] += 1
    m["total_latency"] += latency_s
    m["avg_latency"] = round(m["total_latency"] / m["total_calls"], 2)
    m["last_used"] = datetime.now().isoformat()

    if success:
        m["success_count"] += 1
    else:
        m["fail_count"] += 1

    m["success_rate"] = round(m["success_count"] / m["total_calls"], 3)

    _save_json(RESPONSE_METRICS_FILE, metrics)


def get_best_model(available_models):
    """
    Pick the best model based on learned performance data.
    Balances speed and reliability.
    """
    metrics = _load_json(RESPONSE_METRICS_FILE, {})

    if not metrics:
        return available_models[0] if available_models else None

    scored = []
    for model in available_models:
        if model in metrics:
            m = metrics[model]
            # Score = success_rate * 100 - avg_latency_penalty
            latency_penalty = min(m["avg_latency"] / 2, 30)  # Cap at 30
            score = (m["success_rate"] * 100) - latency_penalty
            scored.append((model, score))
        else:
            scored.append((model, 50))  # Unknown model gets neutral score

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[0][0]


# ==========================================
# PATTERN LEARNING — Detect recurring needs
# ==========================================

def learn_pattern(category, pattern_key, value):
    """Store a learned pattern for future reference."""
    patterns = _load_json(PATTERNS_FILE, {})

    if category not in patterns:
        patterns[category] = {}

    patterns[category][pattern_key] = {
        "value": value,
        "learned_at": datetime.now().isoformat(),
        "confidence": patterns.get(category, {}).get(pattern_key, {}).get("confidence", 0) + 1
    }

    _save_json(PATTERNS_FILE, patterns)


def get_patterns(category=None):
    """Retrieve learned patterns."""
    patterns = _load_json(PATTERNS_FILE, {})
    if category:
        return patterns.get(category, {})
    return patterns


# ==========================================
# PROMPT TUNING — Learn what prompts work
# ==========================================

def record_prompt_effectiveness(prompt_template, task_type, quality_score):
    """
    Track which prompts produce the best results.
    quality_score: 0-10 rating of output quality.
    """
    tuning = _load_json(PROMPT_TUNING_FILE, {})

    key = f"{task_type}"
    if key not in tuning:
        tuning[key] = {
            "attempts": [],
            "best_score": 0,
            "best_prompt": None
        }

    tuning[key]["attempts"].append({
        "timestamp": datetime.now().isoformat(),
        "prompt_preview": prompt_template[:300],
        "score": quality_score
    })

    # Keep last 20 attempts per type
    tuning[key]["attempts"] = tuning[key]["attempts"][-20:]

    if quality_score > tuning[key]["best_score"]:
        tuning[key]["best_score"] = quality_score
        tuning[key]["best_prompt"] = prompt_template[:500]

    _save_json(PROMPT_TUNING_FILE, tuning)


def get_best_prompt(task_type):
    """Retrieve the best-performing prompt for a task type."""
    tuning = _load_json(PROMPT_TUNING_FILE, {})
    entry = tuning.get(task_type, {})
    return entry.get("best_prompt")


# ==========================================
# SELF-ASSESSMENT
# ==========================================

def generate_self_assessment():
    """
    Generate an overall self-assessment based on all learning data.
    This is what drives autonomous improvement.
    """
    metrics = _load_json(RESPONSE_METRICS_FILE, {})
    errors = _load_json(ERROR_MEMORY_FILE, [])
    patterns = _load_json(PATTERNS_FILE, {})

    # Calculate overall stats
    total_calls = sum(m.get("total_calls", 0) for m in metrics.values())
    total_success = sum(m.get("success_count", 0) for m in metrics.values())
    overall_success_rate = round(total_success / max(total_calls, 1), 3)

    avg_latencies = {name: m["avg_latency"] for name, m in metrics.items() if m.get("avg_latency")}
    frequent_errors = [e for e in errors if e.get("frequency", 1) >= 3]

    assessment = {
        "generated_at": datetime.now().isoformat(),
        "total_interactions": total_calls,
        "overall_success_rate": overall_success_rate,
        "model_performance": avg_latencies,
        "recurring_errors": len(frequent_errors),
        "patterns_learned": sum(len(v) for v in patterns.values()) if isinstance(patterns, dict) else 0,
        "recommendations": [],
    }

    # Generate recommendations
    if overall_success_rate < 0.8:
        assessment["recommendations"].append(
            "Success rate below 80%. Review error_memory.json for frequent failures."
        )

    for model, latency in avg_latencies.items():
        if latency > 120:
            assessment["recommendations"].append(
                f"Model '{model}' averaging {latency}s per response. Consider using a lighter model."
            )

    if frequent_errors:
        assessment["recommendations"].append(
            f"{len(frequent_errors)} recurring error patterns detected. Prioritize fixes."
        )

    if not assessment["recommendations"]:
        assessment["recommendations"].append("System performing within acceptable parameters.")

    return assessment


# ==========================================
# UTILITIES
# ==========================================

def _load_json(path, default=None):
    if default is None:
        default = {}
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default


def _save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        log(f"Save error ({path}): {e}")
