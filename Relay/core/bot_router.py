# core/bot_router.py
# 🛡️ Enhanced with full Reliability Governor controls via Telegram

import os
import threading
import json
import time
from services.telegram_service import send_telegram_message
from core.logger import log, LOG_FILE
from core.bot_bridge import feed_input, is_waiting
from jobs.talktime_job import run_talktime_automation
from jobs.campaign_job import run_campaign_automation
from core.learning_scheduler import run_daily_learning
from core.llm_research_agent import run_llm_research

# System Monitor & Learning
from agents.system_monitor import (
    quick_status, full_diagnostic, format_status_message,
    start_monitor, get_health_trends
)
from agents.adaptive_learning import generate_self_assessment, get_known_errors, get_frequent_errors
from agents.react_agent import run_react
from agents.rag_engine import search as rag_search, add_directory, get_index_stats

# 🛡️ Reliability Governor
from core.reliability import (
    structured_log, RELIABILITY_DIR, ALERT_LOG_FILE, SELF_HEAL_LOG_FILE,
    STRUCTURED_LOG_FILE, _consecutive_failures,
)
from core.observability import metrics_collector
from core.circuit_breaker import (
    ollama_breaker, telegram_breaker, web_api_breaker,
    get_all_breaker_status,
)

# Track the default chat_id for alerts
_alert_chat_id = None

# 🏗️ Workspace Tools
from tools.workspace_tools import (
    workspace_build_report, workspace_list, workspace_run_tests,
    init_workspace,
)


def get_main_menu():
    keyboard = {
        "keyboard": [
            [{"text": "📞 Run Talktime"}, {"text": "📢 Run Campaign"}],
            [{"text": "📊 System Status"}, {"text": "🩺 System Health"}],
            [{"text": "🧠 Learn Market"}, {"text": "📈 Self Report"}],
            [{"text": "🔍 ReAct Agent"}, {"text": "📚 RAG Index"}],
            [{"text": "🤖 Multi-Agent Task"}, {"text": "🏗️ Workspace"}],
            [{"text": "🛡️ Reliability"}, {"text": "📉 Observability"}],
            [{"text": "🔌 Circuit Breakers"}, {"text": "🚨 Alerts Log"}],
            [{"text": "🔧 Self-Healing Log"}, {"text": "❌ Error Memory"}],
            [{"text": "ℹ️ Help"}],
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False
    }
    return json.dumps(keyboard)


def _send_health_alert(message):
    """Callback for background monitor to send alerts via Telegram."""
    if _alert_chat_id:
        send_telegram_message(message, chat_id=_alert_chat_id)


def init_monitor(chat_id):
    """Initialize background system monitor with alert routing."""
    global _alert_chat_id
    _alert_chat_id = chat_id
    start_monitor(interval=120, alert_callback=_send_health_alert)
    log("🔍 System Monitor Agent linked to Telegram alerts.")


def handle_help(chat_id):
    msg = (
        "🤖 *Relay AI Operator v5.0 Pro*\n\n"
        "*— Automation —*\n"
        "📞 Talktime → Run report\n"
        "📢 Campaign → Run automation\n\n"
        "*— Intelligence —*\n"
        "🧠 Learn Market → Industry scan\n"
        "🔍 ReAct → `/react <goal>` deep reasoning\n"
        "🌐 Web search → `/web <query>` real-time\n"
        "📚 RAG → `/rag <query>` knowledge search\n"
        "🤖 Multi-Agent → `/mas <goal>` collaborative\n\n"
        "*— Monitoring —*\n"
        "📊 Status → View recent logs\n"
        "🩺 Health → System diagnostics\n"
        "📈 Self Report → AI performance metrics\n\n"
        "*— Reliability Governor —*\n"
        "🛡️ Reliability → Full reliability dashboard\n"
        "📉 Observability → Metrics & error rates\n"
        "🔌 Circuit Breakers → Service health gates\n"
        "🚨 Alerts Log → Recent system alerts\n"
        "🔧 Self-Healing → Recovery attempt log\n"
        "❌ Error Memory → Known error patterns\n\n"
        "*— Development Workspace —*\n"
        "🏗️ Workspace → Agent dev workspace report\n"
        "`/workspace` — Workspace status report\n"
        "`/ws_list` — Browse workspace files\n"
        "`/ws_tests` — Run workspace tests\n\n"
        "*— Reliability Commands —*\n"
        "`/cb_status` — Circuit breaker states\n"
        "`/cb_reset <name>` — Reset a breaker\n"
        "`/metrics` — Full observability metrics\n"
        "`/alerts` — Recent alerts\n"
        "`/healing` — Self-healing history\n"
        "`/errors` — Known error patterns\n"
        "`/errors_frequent` — Recurring errors\n"
        "`/structured_log` — Recent structured logs\n"
        "`/full_diagnostic` — Deep system diagnostic\n"
        "`/clear_alerts` — Clear alert log\n"
        "`/health_trend` — Health score over time\n"
    )
    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_status(chat_id):
    log_content = "No recent logs found."
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                f.seek(0, 2)
                size = f.tell()
                f.seek(max(0, size - 4000))
                log_content = f.read()
                if "\n" in log_content:
                    log_content = log_content.split("\n", 1)[1]
        except:
            log_content = "Error reading logs."
    
    log_content = log_content.replace("`", "'")
    status_msg = f"📊 *Recent System Logs:*\n\n```\n{log_content}\n```"
    send_telegram_message(status_msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_health(chat_id):
    """Real-time system health diagnostics."""
    try:
        status = quick_status()
        msg = format_status_message(status)

        # Add trends if available
        trends = get_health_trends()
        if trends.get("trend") not in ["unknown", "insufficient_data"]:
            msg += (
                f"\n\n📉 *Trend:* {trends['trend'].upper()}\n"
                f"  Avg Score: {trends['avg_score']}\n"
                f"  {trends.get('recommendation', '')}"
            )
    except Exception as e:
        msg = f"⚠️ Health check failed: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_self_report(chat_id):
    """Show agent self-assessment and learning report."""
    try:
        assessment = generate_self_assessment()
        msg = (
            "📈 *Agent Self-Assessment Report*\n\n"
            f"📊 Total Interactions: {assessment['total_interactions']}\n"
            f"✅ Success Rate: {assessment['overall_success_rate']*100:.1f}%\n"
            f"🔁 Recurring Errors: {assessment['recurring_errors']}\n"
            f"🧩 Patterns Learned: {assessment['patterns_learned']}\n\n"
            "*Model Performance (avg latency):*\n"
        )
        for model, latency in assessment.get("model_performance", {}).items():
            msg += f"  • {model}: {latency}s\n"

        msg += "\n*Recommendations:*\n"
        for rec in assessment.get("recommendations", []):
            msg += f"  → {rec}\n"

    except Exception as e:
        msg = f"⚠️ Self-report failed: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


# ==========================================
# 🛡️ RELIABILITY GOVERNOR COMMANDS
# ==========================================

def handle_reliability_dashboard(chat_id):
    """Full reliability governor dashboard."""
    try:
        # System health
        status = quick_status()
        score = status.get("score", 0)
        tier = status.get("tier", "unknown")

        # Circuit breakers
        breakers = get_all_breaker_status()

        # Observability
        obs = metrics_collector.get_dashboard()
        overall = obs.get("overall", {})

        # Recent alerts count
        alert_count = 0
        if os.path.exists(ALERT_LOG_FILE):
            try:
                with open(ALERT_LOG_FILE, "r", encoding="utf-8") as f:
                    alert_count = sum(1 for _ in f)
            except:
                pass

        # Self-healing count
        heal_count = 0
        if os.path.exists(SELF_HEAL_LOG_FILE):
            try:
                with open(SELF_HEAL_LOG_FILE, "r", encoding="utf-8") as f:
                    heal_count = sum(1 for _ in f)
            except:
                pass

        tier_emoji = {"optimal": "🟢", "moderate": "🟡", "degraded": "🟠", "critical": "🔴"}
        cb_emoji = {"CLOSED": "🟢", "HALF_OPEN": "🟡", "OPEN": "🔴"}

        msg = (
            f"🛡️ *Reliability Governor Dashboard*\n\n"
            f"*System Health:*\n"
            f"  {tier_emoji.get(tier, '⚪')} Score: {score}/100 ({tier.upper()})\n\n"
            
            f"*Error Rate:* {round(overall.get('error_rate', 0) * 100, 2)}%\n"
            f"*Avg Latency:* {overall.get('avg_latency_ms', 0)}ms\n"
            f"*P95 Latency:* {overall.get('p95_latency_ms', 0)}ms\n\n"
            
            f"*Circuit Breakers:*\n"
        )
        for name, cb in breakers.items():
            state = cb.get("state", "UNKNOWN")
            msg += f"  {cb_emoji.get(state, '⚪')} {name}: {state} ({cb.get('failure_count', 0)}/{cb.get('failure_threshold', 0)} fails)\n"

        msg += (
            f"\n*Activity:*\n"
            f"  🚨 Alerts: {alert_count}\n"
            f"  🔧 Self-healing attempts: {heal_count}\n\n"
            f"_Use /help for all commands_"
        )
    except Exception as e:
        msg = f"⚠️ Reliability dashboard error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_observability(chat_id):
    """Full observability metrics dashboard."""
    try:
        msg = metrics_collector.format_dashboard_message()
    except Exception as e:
        msg = f"⚠️ Observability error: {e}"
    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_circuit_breakers(chat_id):
    """Show circuit breaker status for all services."""
    try:
        breakers = get_all_breaker_status()
        cb_emoji = {"CLOSED": "🟢", "HALF_OPEN": "🟡", "OPEN": "🔴"}

        msg = "🔌 *Circuit Breaker Status*\n\n"
        for name, cb in breakers.items():
            state = cb.get("state", "UNKNOWN")
            msg += (
                f"{cb_emoji.get(state, '⚪')} *{name.upper()}*\n"
                f"  State: {state}\n"
                f"  Failures: {cb.get('failure_count', 0)}/{cb.get('failure_threshold', 0)}\n"
                f"  Successes: {cb.get('success_count', 0)}\n"
                f"  Recovery Timeout: {cb.get('recovery_timeout', 0)}s\n\n"
            )

        msg += "_Use `/cb_reset <name>` to force-reset a breaker_"
    except Exception as e:
        msg = f"⚠️ Circuit breaker error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_cb_reset(name, chat_id):
    """Force-reset a circuit breaker by name."""
    breaker_map = {
        "ollama": ollama_breaker,
        "telegram": telegram_breaker,
        "web_api": web_api_breaker,
        "web": web_api_breaker,
    }

    name_lower = name.strip().lower()
    if name_lower in breaker_map:
        breaker_map[name_lower].force_reset()
        send_telegram_message(f"✅ Circuit breaker `{name_lower}` has been force-reset to CLOSED.", chat_id=chat_id)
        structured_log(
            component="bot_router",
            operation="cb_reset",
            status="success",
            extra={"breaker": name_lower, "triggered_by": "telegram"},
        )
    else:
        send_telegram_message(
            f"⚠️ Unknown breaker: `{name}`\n\nAvailable: `ollama`, `telegram`, `web_api`",
            chat_id=chat_id,
        )


def handle_alerts_log(chat_id):
    """Show recent system alerts."""
    try:
        if not os.path.exists(ALERT_LOG_FILE):
            send_telegram_message("🚨 No alerts recorded yet.", chat_id=chat_id)
            return

        with open(ALERT_LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            send_telegram_message("🚨 No alerts recorded yet.", chat_id=chat_id)
            return

        msg = "🚨 *Recent System Alerts*\n\n"
        for line in lines[-10:]:  # Last 10 alerts
            try:
                alert = json.loads(line.strip())
                ts = alert.get("timestamp", "?")[:19]
                severity = alert.get("severity", "?")
                comp = alert.get("component", alert.get("alert_type", "?"))
                summary = alert.get("error_summary", alert.get("details", ""))
                if isinstance(summary, dict):
                    summary = json.dumps(summary)[:100]
                else:
                    summary = str(summary)[:100]

                sev_emoji = "🔴" if severity == "critical" else "🟡"
                msg += f"{sev_emoji} `{ts}` *{comp}*\n  {summary}\n\n"
            except:
                pass

        msg += f"_Total alerts: {len(lines)} | Showing last 10_\n_Use `/clear_alerts` to clear_"
    except Exception as e:
        msg = f"⚠️ Alert log error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_clear_alerts(chat_id):
    """Clear the alert log file."""
    try:
        if os.path.exists(ALERT_LOG_FILE):
            os.remove(ALERT_LOG_FILE)
        send_telegram_message("✅ Alert log cleared.", chat_id=chat_id)
        structured_log(
            component="bot_router",
            operation="clear_alerts",
            status="success",
            extra={"triggered_by": "telegram"},
        )
    except Exception as e:
        send_telegram_message(f"⚠️ Failed to clear alerts: {e}", chat_id=chat_id)


def handle_self_healing_log(chat_id):
    """Show recent self-healing attempts."""
    try:
        if not os.path.exists(SELF_HEAL_LOG_FILE):
            send_telegram_message("🔧 No self-healing attempts recorded yet.", chat_id=chat_id)
            return

        with open(SELF_HEAL_LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            send_telegram_message("🔧 No self-healing attempts recorded yet.", chat_id=chat_id)
            return

        msg = "🔧 *Self-Healing History*\n\n"
        total_success = 0
        total = len(lines)

        for line in lines[-10:]:
            try:
                entry = json.loads(line.strip())
                ts = entry.get("timestamp", "?")[:19]
                comp = entry.get("component", "?")
                action = entry.get("healing_action", "?")
                success = entry.get("success", False)
                emoji = "✅" if success else "❌"
                if success:
                    total_success += 1

                msg += f"{emoji} `{ts}` *{comp}*\n  Action: {action}\n\n"
            except:
                pass

        # Count successes in all entries
        for line in lines:
            try:
                entry = json.loads(line.strip())
                if entry.get("success"):
                    total_success += 1
            except:
                pass

        msg += f"_Total: {total} | Showing last 10_"
    except Exception as e:
        msg = f"⚠️ Self-healing log error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_error_memory(chat_id):
    """Show known error patterns from adaptive learning."""
    try:
        errors = get_known_errors()
        if not errors:
            send_telegram_message("❌ No errors in memory yet.", chat_id=chat_id)
            return

        msg = "❌ *Known Error Patterns*\n\n"
        for err in errors[-15:]:  # Last 15 errors
            freq = err.get("frequency", 1)
            freq_emoji = "🔥" if freq >= 5 else "⚠️" if freq >= 3 else "ℹ️"
            agent = err.get("agent", "?")
            etype = err.get("error_type", "?")
            resolution = err.get("resolution", "None")

            msg += (
                f"{freq_emoji} *{agent}* — `{etype}`\n"
                f"  Frequency: {freq}x\n"
                f"  Resolution: {resolution}\n\n"
            )

        msg += f"_Total unique errors: {len(errors)}_"
    except Exception as e:
        msg = f"⚠️ Error memory failed: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_frequent_errors(chat_id):
    """Show frequently recurring errors."""
    try:
        freq_errors = get_frequent_errors(min_frequency=3)
        if not freq_errors:
            send_telegram_message("✅ No frequently recurring errors detected.", chat_id=chat_id)
            return

        msg = "🔥 *Frequently Recurring Errors*\n\n"
        for err in freq_errors:
            msg += (
                f"🔴 *{err.get('agent', '?')}* — `{err.get('error_type', '?')}`\n"
                f"  Frequency: {err.get('frequency', 0)}x\n"
                f"  Context: {str(err.get('context', ''))[:100]}\n"
                f"  Resolution: {err.get('resolution', 'None')}\n\n"
            )
    except Exception as e:
        msg = f"⚠️ Frequent errors check failed: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_structured_log(chat_id):
    """Show recent structured log entries."""
    try:
        if not os.path.exists(STRUCTURED_LOG_FILE):
            send_telegram_message("📋 No structured logs yet.", chat_id=chat_id)
            return

        with open(STRUCTURED_LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            send_telegram_message("📋 No structured logs yet.", chat_id=chat_id)
            return

        msg = "📋 *Recent Structured Logs*\n\n"
        for line in lines[-8:]:
            try:
                entry = json.loads(line.strip())
                ts = entry.get("timestamp", "?")[:19]
                comp = entry.get("component", "?")
                op = entry.get("operation", "?")
                st = entry.get("status", "?")
                latency = entry.get("latency_ms", "")

                st_emoji = "✅" if st == "success" else "❌" if st == "failure" else "🔄" if st == "retry" else "⚠️"
                lat_str = f" ({latency}ms)" if latency else ""

                msg += f"{st_emoji} `{ts}` {comp}.{op}{lat_str}\n"

                if entry.get("error_msg"):
                    msg += f"   ⤷ {entry['error_msg'][:80]}\n"
                msg += "\n"
            except:
                pass

        msg += f"_Total entries: {len(lines)} | Showing last 8_"
    except Exception as e:
        msg = f"⚠️ Structured log error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


def handle_full_diagnostic(chat_id):
    """Run and display a deep system diagnostic."""
    send_telegram_message("🔬 Running full system diagnostic...", chat_id=chat_id)

    def run_diagnostic(cid):
        try:
            diag = full_diagnostic()
            snapshot = diag.get("snapshot", {})
            score = diag.get("score", 0)
            tier = diag.get("tier", "unknown")
            trends = diag.get("trends", {})
            config = diag.get("adaptive_config", {})

            tier_emoji = {"optimal": "🟢", "moderate": "🟡", "degraded": "🟠", "critical": "🔴"}

            msg = (
                f"🔬 *Full System Diagnostic*\n\n"
                f"{tier_emoji.get(tier, '⚪')} *Health: {score}/100 ({tier.upper()})*\n\n"
                
                f"*Resources:*\n"
                f"  🖥 CPU: {snapshot.get('cpu_percent', '?')}%\n"
                f"  🧠 Memory: {snapshot.get('memory', {}).get('percent', '?')}% "
                f"({snapshot.get('memory', {}).get('available_gb', '?')}GB free)\n"
                f"  💾 Disk: {snapshot.get('disk', {}).get('percent', '?')}%\n"
                f"  🐍 Python Procs: {snapshot.get('python_processes', '?')}\n"
                f"  🤖 Ollama: {snapshot.get('ollama_status', '?')}\n"
                f"  🌐 Network: {'✅' if snapshot.get('network_ok') else '❌'}\n\n"
                
                f"*Trends:*\n"
                f"  Direction: {trends.get('trend', 'unknown').upper()}\n"
                f"  Avg Score: {trends.get('avg_score', 0)}\n"
                f"  Samples: {trends.get('samples', 0)}\n"
                f"  {trends.get('recommendation', '')}\n\n"
                
                f"*Adaptive Config:*\n"
                f"  Tier: {config.get('tier', '?')}\n"
                f"  LLM Concurrency: {config.get('max_concurrent_llm', '?')}\n"
                f"  Model: {config.get('preferred_model', '?')}\n"
                f"  Fallback: {config.get('fallback_model', '?')}\n"
                f"  Token Limit: {config.get('num_predict', '?')}\n"
                f"  Timeout: {config.get('timeout', '?')}s"
            )
            send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=cid)
        except Exception as e:
            send_telegram_message(f"⚠️ Diagnostic failed: {e}", chat_id=cid)

    threading.Thread(target=run_diagnostic, args=(chat_id,), daemon=True).start()


def handle_health_trend(chat_id):
    """Show health score trend over time."""
    try:
        trend_data = metrics_collector.get_health_trend(last_n=20)
        if not trend_data:
            send_telegram_message("📈 No health trend data yet. System needs to run for a while.", chat_id=chat_id)
            return

        msg = "📈 *Health Score Trend*\n\n"
        msg += "```\n"
        for entry in trend_data:
            ts = entry.get("timestamp", "?")[:16]
            err_rate = round(entry.get("error_rate", 0) * 100, 1)
            avg_lat = round(entry.get("avg_latency_ms", 0))
            bar = "█" * max(1, int(max(0, 100 - err_rate * 10) / 10))
            msg += f"{ts} | Err: {err_rate:5.1f}% | Lat: {avg_lat:5d}ms {bar}\n"
        msg += "```"

    except Exception as e:
        msg = f"⚠️ Health trend error: {e}"

    send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)


# ==========================================
# MAIN ROUTE FUNCTION
# ==========================================

def route_command(text, chat_id):
    cmd = text.strip()

    # Initialize monitor on first interaction
    global _alert_chat_id
    if not _alert_chat_id:
        init_monitor(chat_id)

    # --- Core Commands ---
    if cmd in ["/start", "/help", "ℹ️ Help"]:
        handle_help(chat_id)
        return True

    elif cmd in ["/talktime", "📞 Run Talktime"]:
        send_telegram_message("📞 Starting Talktime Automation...", chat_id=chat_id)
        threading.Thread(target=run_talktime_automation, kwargs={"chat_id": chat_id}, daemon=True).start()
        return True

    elif cmd in ["/campaign", "📢 Run Campaign"]:
        send_telegram_message("📢 Starting Campaign Automation...", chat_id=chat_id)
        threading.Thread(target=run_campaign_automation, kwargs={"chat_id": chat_id}, daemon=True).start()
        return True

    elif cmd in ["/status", "📊 System Status"]:
        handle_status(chat_id)
        return True

    elif cmd in ["/health", "🩺 System Health"]:
        handle_health(chat_id)
        return True

    elif cmd in ["/report", "📈 Self Report"]:
        handle_self_report(chat_id)
        return True

    elif cmd in ["/learn", "🧠 Learn Market"]:
        send_telegram_message("🧠 Scanning market trends...", chat_id=chat_id)
        threading.Thread(target=run_daily_learning, kwargs={"chat_id": chat_id}, daemon=True).start()
        return True

    # --- ReAct Agent ---
    elif cmd in ["🔍 ReAct Agent"]:
        send_telegram_message("🔍 Use `/react <your goal>` to start a reasoning chain.", chat_id=chat_id)
        return True

    elif cmd.startswith("/react"):
        goal = cmd.replace("/react", "").strip()
        if not goal:
            send_telegram_message("⚠️ Usage: `/react <your goal>`\nExample: `/react How does the campaign API work?`", chat_id=chat_id)
            return True

        send_telegram_message(f"🔄 ReAct Agent reasoning about: *{goal}*\n⏳ This may take a moment...", chat_id=chat_id)

        def run_react_thread(g, cid):
            result = run_react(g)
            steps_summary = "\n".join(
                f"  {s['step']}. 💭 {s['thought'][:80]}... → 🔧 {s['action']}"
                for s in result['steps'][-5:]
            )
            status_emoji = "✅" if result['success'] else "⚠️"
            msg = (
                f"{status_emoji} *ReAct Result* ({result['total_steps']} steps, {result['elapsed_s']}s)\n\n"
                f"*Reasoning Trail:*\n{steps_summary}\n\n"
                f"*Answer:*\n{result['answer'][:2000]}"
            )
            send_telegram_message(msg, chat_id=cid)

        threading.Thread(target=run_react_thread, args=(goal, chat_id), daemon=True).start()
        return True
        
    # --- Web Intelligence ---
    elif cmd.startswith("/web"):
        query = cmd.replace("/web", "").strip()
        if not query:
            send_telegram_message("⚠️ Usage: `/web <search query>`", chat_id=chat_id)
            return True
            
        send_telegram_message(f"🌐 Searching web for: *{query}*...", chat_id=chat_id)
        
        def run_web_search_thread(q, cid):
            from tools.web_tools import web_search
            result = web_search(q)
            msg = f"🌐 *Web Search Results for '{q}':*\n\n{result}"
            send_telegram_message(msg, chat_id=cid)
            
        threading.Thread(target=run_web_search_thread, args=(query, chat_id), daemon=True).start()
        return True

    # --- RAG Commands ---
    elif cmd in ["📚 RAG Index"]:
        try:
            stats = get_index_stats()
            msg = (
                f"📚 *RAG Knowledge Base*\n\n"
                f"📊 Total Chunks: {stats['total_chunks']}\n"
                f"📁 Sources: {stats['sources']}\n"
                f"🏷 Types: {json.dumps(stats['types'], indent=2)}\n\n"
                "Commands:\n"
                "`/rag <query>` — Semantic search\n"
                "`/rag_index` — Re-index codebase"
            )
        except Exception as e:
            msg = f"⚠️ RAG stats error: {e}"
        send_telegram_message(msg, chat_id=chat_id)
        return True

    elif cmd.startswith("/rag_index"):
        send_telegram_message("📚 Indexing codebase into RAG... This may take a minute.", chat_id=chat_id)

        def run_index_thread(cid):
            try:
                total = add_directory(os.path.join(os.getcwd()))
                send_telegram_message(f"✅ RAG indexed {total} chunks from codebase.", chat_id=cid)
            except Exception as e:
                send_telegram_message(f"⚠️ Indexing error: {e}", chat_id=cid)

        threading.Thread(target=run_index_thread, args=(chat_id,), daemon=True).start()
        return True

    elif cmd.startswith("/rag"):
        query = cmd.replace("/rag", "").strip()
        if not query:
            send_telegram_message("⚠️ Usage: `/rag <search query>`", chat_id=chat_id)
            return True

        try:
            results = rag_search(query, top_k=3)
            if results:
                msg = "📚 *RAG Search Results:*\n\n"
                for i, r in enumerate(results, 1):
                    msg += f"*{i}. [{r['score']}]* `{r['source']}`\n{r['text'][:200]}...\n\n"
            else:
                msg = "📚 No relevant results found. Try `/rag_index` first."
        except Exception as e:
            msg = f"⚠️ RAG search error: {e}"

        send_telegram_message(msg, chat_id=chat_id)
        return True

    # --- Multi-Agent System ---
    elif cmd in ["/mas", "🤖 Multi-Agent Task"]:
        send_telegram_message("🤖 Please specify your goal: `/mas <your objective>`", chat_id=chat_id)
        return True
        
    elif cmd.startswith("/mas"):
        goal = cmd.replace("/mas", "").strip()
        if not goal:
             send_telegram_message("⚠️ Please provide a goal. Example: `/mas Research lead list API`", chat_id=chat_id)
             return True
             
        send_telegram_message(f"🚀 Starting Multi-Agent Session for: *{goal}*\n\n_Agents will report their progress here._", chat_id=chat_id)
        
        def run_mas_thread(g, cid):
            from core.multi_agent import mas
            
            # Helper to send agent messages back to telegram
            def _tg_update(text):
                send_telegram_message(text, chat_id=cid)
                
            mas.set_callback(_tg_update)
            mas.start(goal=g)  # Resets history and starts threads
            
            # Wait for completion or timeout (max 300s), with 10s polling
            elapsed = 0
            max_wait = 300
            ping_interval = 60  # Send a "still working" ping every 60s

            while elapsed < max_wait:
                time.sleep(10)
                elapsed += 10
                if not mas.is_running:
                    break
                # Keep the user informed on long sessions
                if elapsed % ping_interval == 0 and mas.is_running:
                    with mas._history_lock:
                        msg_count = len(mas.history)
                    send_telegram_message(
                        f"⏳ MAS still working… ({elapsed}s elapsed, {msg_count} messages exchanged)",
                        chat_id=cid
                    )
            
            if mas.is_running:
                mas.stop()
            send_telegram_message("🏁 *Multi-Agent Session completed.*", chat_id=cid)
            
        threading.Thread(target=run_mas_thread, args=(goal, chat_id), daemon=True).start()
        return True

    elif cmd in ["/mas_stop", "/mas_kill"]:
        from core.multi_agent import mas
        if mas.is_running:
            mas.stop()
            send_telegram_message("🛑 *Multi-Agent session has been manually terminated.*", chat_id=chat_id)
        else:
            send_telegram_message("ℹ️ No active MAS session found.", chat_id=chat_id)
        return True

    elif cmd in ["/sys_clean", "/kill_bg"]:
        send_telegram_message("🧹 *Cleaning up background processes (Chrome/Chromedriver)...*", chat_id=chat_id)
        try:
            # Atomic kill for browser orphans
            os.system('taskkill /F /IM chromedriver.exe /T >nul 2>&1')
            os.system('taskkill /F /IM chrome.exe /T >nul 2>&1')
            
            # Also stop MAS if running
            from core.multi_agent import mas
            if mas.is_running:
                mas.stop()
            
            send_telegram_message("✅ *Cleanup complete.* All orphaned browser processes removed and active missions stopped.", chat_id=chat_id)
        except Exception as e:
            send_telegram_message(f"⚠️ Cleanup error: {e}", chat_id=chat_id)
        return True

    # ==========================================
    # 🛡️ RELIABILITY GOVERNOR COMMANDS
    # ==========================================

    elif cmd in ["/reliability", "🛡️ Reliability"]:
        handle_reliability_dashboard(chat_id)
        return True

    elif cmd in ["/metrics", "/observability", "📉 Observability"]:
        handle_observability(chat_id)
        return True

    elif cmd in ["/cb_status", "/breakers", "🔌 Circuit Breakers"]:
        handle_circuit_breakers(chat_id)
        return True

    elif cmd.startswith("/cb_reset"):
        name = cmd.replace("/cb_reset", "").strip()
        if not name:
            send_telegram_message("⚠️ Usage: `/cb_reset <name>`\nAvailable: `ollama`, `telegram`, `web_api`", chat_id=chat_id)
            return True
        handle_cb_reset(name, chat_id)
        return True

    elif cmd in ["/alerts", "🚨 Alerts Log"]:
        handle_alerts_log(chat_id)
        return True

    elif cmd == "/clear_alerts":
        handle_clear_alerts(chat_id)
        return True

    elif cmd in ["/healing", "🔧 Self-Healing Log"]:
        handle_self_healing_log(chat_id)
        return True

    elif cmd in ["/errors", "❌ Error Memory"]:
        handle_error_memory(chat_id)
        return True

    elif cmd == "/errors_frequent":
        handle_frequent_errors(chat_id)
        return True

    elif cmd in ["/structured_log", "/slog"]:
        handle_structured_log(chat_id)
        return True

    elif cmd == "/full_diagnostic":
        handle_full_diagnostic(chat_id)
        return True

    elif cmd == "/health_trend":
        handle_health_trend(chat_id)
        return True

    # ==========================================
    # 🏗️ WORKSPACE COMMANDS
    # ==========================================

    elif cmd in ["/workspace", "🏗️ Workspace"]:
        try:
            report = workspace_build_report()
            msg = (
                "🏗️ *Agent Development Workspace*\n\n"
                f"📁 Features: {report.get('features', 0)} files\n"
                f"🧪 Tests: {report.get('tests', 0)} files\n"
                f"📦 Staged: {report.get('staged', 0)} files\n"
                f"📊 Builds: {report.get('builds', 0)} files\n\n"
            )

            staged = report.get('staged_details', [])
            if staged:
                msg += "*Staged Files:*\n"
                for s in staged:
                    status_emoji = "✅" if s.get('status') == 'promoted' else "🔄" if s.get('status') == 'pending_review' else "⚪"
                    msg += f"  {status_emoji} `{s['file']}` — {s.get('description', 'No description')[:60]}\n"
                msg += "\n"

            recent = report.get('recent_actions', [])
            if recent:
                msg += "*Recent Actions:*\n"
                for a in recent[-5:]:
                    msg += f"  • `{a.get('action', '?')}` → {a.get('target', '?')[:40]}\n"

            msg += (
                "\n*Commands:*\n"
                "`/ws_list` — Browse workspace files\n"
                "`/ws_tests` — Run all workspace tests\n"
                "`/mas <goal>` — Start an agent dev session\n"
            )
        except Exception as e:
            msg = f"⚠️ Workspace report error: {e}"
        send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)
        return True

    elif cmd.startswith("/ws_list"):
        subdir = cmd.replace("/ws_list", "").strip()
        try:
            result = workspace_list(subdir)
            if "error" in result:
                msg = f"⚠️ {result['error']}"
            else:
                items = result.get("items", [])
                msg = f"📂 *Workspace: {result.get('directory', 'teams/')}*\n\n"
                if not items:
                    msg += "_Empty directory_"
                else:
                    for item in items:
                        icon = "📁" if item['type'] == 'directory' else "📄"
                        size = f" ({item['size']}B)" if item.get('size') else ""
                        msg += f"{icon} `{item['name']}`{size}\n"
        except Exception as e:
            msg = f"⚠️ List error: {e}"
        send_telegram_message(msg, reply_markup=get_main_menu(), chat_id=chat_id)
        return True

    elif cmd == "/ws_tests":
        send_telegram_message("🧪 Running workspace tests...", chat_id=chat_id)

        def run_ws_tests_thread(cid):
            try:
                result = workspace_run_tests()
                if "error" in result:
                    send_telegram_message(f"⚠️ {result['error']}", chat_id=cid)
                    return

                all_passed = result.get('all_passed', False)
                status_emoji = "✅" if all_passed else "❌"
                msg = (
                    f"{status_emoji} *Workspace Test Results*\n\n"
                    f"Total: {result.get('total', 0)} | "
                    f"Passed: {result.get('passed', 0)} | "
                    f"Failed: {result.get('failed', 0)}\n\n"
                )
                for r in result.get('results', []):
                    emoji = "✅" if r.get('passed') else "❌"
                    msg += f"{emoji} `{r['file']}` ({r.get('elapsed_s', 0)}s)\n"
                    if not r.get('passed') and r.get('stderr'):
                        msg += f"  ⤷ {r['stderr'][:150]}\n"

                send_telegram_message(msg, chat_id=cid)
            except Exception as e:
                send_telegram_message(f"⚠️ Test run error: {e}", chat_id=cid)

        threading.Thread(target=run_ws_tests_thread, args=(chat_id,), daemon=True).start()
        return True

    return False
