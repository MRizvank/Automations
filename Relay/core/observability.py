# core/observability.py
# Observability Engine — Rolling metrics, error rates, latency tracking, health trends
# Provides production-grade observability for all Relay components

import os
import json
import time
import threading
from datetime import datetime, timedelta
from collections import deque
from core.logger import log

# ==========================================
# PATHS
# ==========================================

OBS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "observability")
METRICS_SNAPSHOT_FILE = os.path.join(OBS_DIR, "metrics_snapshot.json")
HEALTH_TREND_FILE = os.path.join(OBS_DIR, "health_trend.jsonl")

os.makedirs(OBS_DIR, exist_ok=True)

# ==========================================
# ROLLING WINDOW CONFIGURATION
# ==========================================

ROLLING_WINDOW_SIZE = 200       # Last N operations per component
TREND_SNAPSHOT_INTERVAL = 60    # Save trend snapshot every 60s
MAX_TREND_ENTRIES = 1440        # ~24 hours at 1 per minute


# ==========================================
# METRICS COLLECTOR
# ==========================================

class MetricsCollector:
    """
    Thread-safe rolling window metrics collector.
    
    Tracks per-component:
        - Total operations
        - Success/failure counts
        - Rolling error rate
        - Average latency
        - P95 latency
        - Tool success rate
        - Agent step count
        - Cost metrics (placeholder)
        - Health trend history
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._operations = {}       # component -> deque of {success, latency_ms, timestamp}
        self._tool_ops = {}         # tool_name -> deque of {success, latency_ms}
        self._model_latency = {}    # model_name -> deque of latency_ms
        self._agent_steps = {}      # agent_name -> total step count
        self._cost_tracker = {}     # model_name -> {"calls": int, "est_cost": float}
        self._last_trend_save = 0

    def record_operation(self, component, operation, success, latency_ms):
        """Record a single operation metric."""
        with self._lock:
            key = component
            if key not in self._operations:
                self._operations[key] = deque(maxlen=ROLLING_WINDOW_SIZE)
            
            self._operations[key].append({
                "operation": operation,
                "success": success,
                "latency_ms": latency_ms,
                "timestamp": time.time(),
            })

            # Track tool-specific metrics
            if "tool" in operation.lower():
                tool_key = f"{component}:{operation}"
                if tool_key not in self._tool_ops:
                    self._tool_ops[tool_key] = deque(maxlen=ROLLING_WINDOW_SIZE)
                self._tool_ops[tool_key].append({
                    "success": success,
                    "latency_ms": latency_ms,
                })

        # Periodically save trends
        now = time.time()
        if now - self._last_trend_save > TREND_SNAPSHOT_INTERVAL:
            self._last_trend_save = now
            threading.Thread(target=self._save_trend_snapshot, daemon=True).start()

    def record_model_latency(self, model_name, latency_s):
        """Track per-model latency for LLM routing decisions."""
        with self._lock:
            if model_name not in self._model_latency:
                self._model_latency[model_name] = deque(maxlen=100)
            self._model_latency[model_name].append(latency_s)

    def record_agent_step(self, agent_name):
        """Increment step count for an agent."""
        with self._lock:
            self._agent_steps[agent_name] = self._agent_steps.get(agent_name, 0) + 1

    def record_cost(self, model_name, estimated_cost=0.0):
        """Track cost per model (for cloud LLM usage)."""
        with self._lock:
            if model_name not in self._cost_tracker:
                self._cost_tracker[model_name] = {"calls": 0, "est_cost": 0.0}
            self._cost_tracker[model_name]["calls"] += 1
            self._cost_tracker[model_name]["est_cost"] += estimated_cost

    # ==========================================
    # COMPUTED METRICS
    # ==========================================

    def get_error_rate(self, component=None):
        """Get rolling error rate for a component or overall."""
        with self._lock:
            if component:
                ops = list(self._operations.get(component, []))
            else:
                ops = []
                for comp_ops in self._operations.values():
                    ops.extend(comp_ops)

        if not ops:
            return 0.0

        failures = sum(1 for op in ops if not op["success"])
        return round(failures / len(ops), 4)

    def get_avg_latency(self, component=None):
        """Get average latency in ms for a component or overall."""
        with self._lock:
            if component:
                ops = list(self._operations.get(component, []))
            else:
                ops = []
                for comp_ops in self._operations.values():
                    ops.extend(comp_ops)

        if not ops:
            return 0.0

        latencies = [op["latency_ms"] for op in ops if op.get("latency_ms")]
        if not latencies:
            return 0.0
        return round(sum(latencies) / len(latencies), 2)

    def get_p95_latency(self, component=None):
        """Get P95 latency in ms."""
        with self._lock:
            if component:
                ops = list(self._operations.get(component, []))
            else:
                ops = []
                for comp_ops in self._operations.values():
                    ops.extend(comp_ops)

        latencies = sorted([op["latency_ms"] for op in ops if op.get("latency_ms")])
        if not latencies:
            return 0.0

        idx = int(len(latencies) * 0.95)
        return latencies[min(idx, len(latencies) - 1)]

    def get_model_avg_latency(self):
        """Get average latency per model."""
        with self._lock:
            result = {}
            for model, latencies in self._model_latency.items():
                lats = list(latencies)
                if lats:
                    result[model] = round(sum(lats) / len(lats), 2)
            return result

    def get_tool_success_rate(self):
        """Get success rate per tool."""
        with self._lock:
            result = {}
            for tool_key, ops in self._tool_ops.items():
                ops_list = list(ops)
                if ops_list:
                    success = sum(1 for op in ops_list if op["success"])
                    result[tool_key] = round(success / len(ops_list), 4)
            return result

    def get_agent_steps(self):
        """Get step counts per agent."""
        with self._lock:
            return dict(self._agent_steps)

    def get_cost_summary(self):
        """Get cost tracking summary."""
        with self._lock:
            return dict(self._cost_tracker)

    # ==========================================
    # DASHBOARD (Full Observability Snapshot)
    # ==========================================

    def get_dashboard(self):
        """
        Get a comprehensive observability dashboard.
        This is the single endpoint for all metrics.
        """
        dashboard = {
            "generated_at": datetime.now().isoformat(),
            "overall": {
                "error_rate": self.get_error_rate(),
                "avg_latency_ms": self.get_avg_latency(),
                "p95_latency_ms": self.get_p95_latency(),
            },
            "per_component": {},
            "model_latency": self.get_model_avg_latency(),
            "tool_success_rates": self.get_tool_success_rate(),
            "agent_steps": self.get_agent_steps(),
            "cost_summary": self.get_cost_summary(),
        }

        # Per-component metrics
        with self._lock:
            components = list(self._operations.keys())

        for comp in components:
            dashboard["per_component"][comp] = {
                "error_rate": self.get_error_rate(comp),
                "avg_latency_ms": self.get_avg_latency(comp),
                "p95_latency_ms": self.get_p95_latency(comp),
                "total_ops": len(self._operations.get(comp, [])),
            }

        # Check alert thresholds
        dashboard["alerts"] = self._check_thresholds(dashboard)

        # Persist snapshot
        try:
            with open(METRICS_SNAPSHOT_FILE, "w", encoding="utf-8") as f:
                json.dump(dashboard, f, indent=2)
        except Exception:
            pass

        return dashboard

    def _check_thresholds(self, dashboard):
        """Check metrics against alert thresholds and return active alerts."""
        alerts = []

        # Import thresholds
        try:
            from core.reliability import (
                TOOL_FAILURE_RATE_THRESHOLD,
                trigger_threshold_alert
            )
        except ImportError:
            return alerts

        # Tool failure rate > 30%
        for tool, rate in dashboard.get("tool_success_rates", {}).items():
            failure_rate = 1 - rate
            if failure_rate > TOOL_FAILURE_RATE_THRESHOLD:
                alert = {
                    "type": "high_tool_failure_rate",
                    "tool": tool,
                    "failure_rate": round(failure_rate, 4),
                    "threshold": TOOL_FAILURE_RATE_THRESHOLD,
                }
                alerts.append(alert)
                trigger_threshold_alert("high_tool_failure_rate", alert)

        # Overall error rate > 30%
        overall_err = dashboard.get("overall", {}).get("error_rate", 0)
        if overall_err > 0.30:
            alert = {
                "type": "high_overall_error_rate",
                "error_rate": overall_err,
            }
            alerts.append(alert)
            trigger_threshold_alert("high_overall_error_rate", alert)

        return alerts

    # ==========================================
    # TREND HISTORY
    # ==========================================

    def _save_trend_snapshot(self):
        """Save a periodic trend snapshot for time-series analysis."""
        try:
            trend_entry = {
                "timestamp": datetime.now().isoformat(),
                "error_rate": self.get_error_rate(),
                "avg_latency_ms": self.get_avg_latency(),
                "p95_latency_ms": self.get_p95_latency(),
            }

            # Append to trend file
            with open(HEALTH_TREND_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(trend_entry) + "\n")

            # Truncate old entries
            self._truncate_trend_file()
        except Exception:
            pass

    def _truncate_trend_file(self):
        """Keep only the last MAX_TREND_ENTRIES entries."""
        try:
            if not os.path.exists(HEALTH_TREND_FILE):
                return
            with open(HEALTH_TREND_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if len(lines) > MAX_TREND_ENTRIES:
                with open(HEALTH_TREND_FILE, "w", encoding="utf-8") as f:
                    f.writelines(lines[-MAX_TREND_ENTRIES:])
        except Exception:
            pass

    def get_health_trend(self, last_n=60):
        """Get recent health trend entries."""
        try:
            if not os.path.exists(HEALTH_TREND_FILE):
                return []
            with open(HEALTH_TREND_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
            entries = []
            for line in lines[-last_n:]:
                try:
                    entries.append(json.loads(line.strip()))
                except Exception:
                    pass
            return entries
        except Exception:
            return []

    # ==========================================
    # FORMATTED OUTPUT
    # ==========================================

    def format_dashboard_message(self):
        """Format a human-readable observability summary for Telegram."""
        d = self.get_dashboard()
        o = d.get("overall", {})

        msg = (
            f"📊 *Relay Observability Dashboard*\n\n"
            f"*Overall Metrics:*\n"
            f"  Error Rate: {round(o.get('error_rate', 0) * 100, 2)}%\n"
            f"  Avg Latency: {o.get('avg_latency_ms', 0)}ms\n"
            f"  P95 Latency: {o.get('p95_latency_ms', 0)}ms\n\n"
        )

        # Per-component
        per_comp = d.get("per_component", {})
        if per_comp:
            msg += "*Per-Component:*\n"
            for comp, metrics in per_comp.items():
                err_pct = round(metrics.get("error_rate", 0) * 100, 2)
                msg += f"  {comp}: {err_pct}% err, {metrics.get('avg_latency_ms', 0)}ms avg\n"
            msg += "\n"

        # Model latency
        model_lat = d.get("model_latency", {})
        if model_lat:
            msg += "*Model Latency (avg):*\n"
            for model, lat in model_lat.items():
                msg += f"  {model}: {lat}s\n"
            msg += "\n"

        # Active alerts
        alerts = d.get("alerts", [])
        if alerts:
            msg += f"🚨 *Active Alerts: {len(alerts)}*\n"
            for a in alerts[:5]:
                msg += f"  • {a.get('type', 'unknown')}\n"

        return msg


# ==========================================
# GLOBAL INSTANCE
# ==========================================

metrics_collector = MetricsCollector()
