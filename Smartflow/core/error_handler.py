# core/error_handler.py
# Enhanced Global Error Handler — Integrated with System Reliability Governor

import traceback
from core.logger import log
from core.reliability import (
    structured_log,
    safe_execute,
    _notify_monitor,
    _send_failure_alert,
    _attempt_self_healing,
    _guess_root_cause,
)


def handle_exception(e, context="General", notify=True, attempt_healing=True):
    """
    Global exception handler with full reliability integration.
    
    Args:
        e: The exception
        context: Where the error occurred (component name)
        notify: Whether to notify system_monitor and alert via Telegram
        attempt_healing: Whether to attempt self-healing
    
    Returns:
        str: Human-readable error message
    """
    error_type = type(e).__name__
    error_msg = str(e)
    tb_str = traceback.format_exc()

    # 1. Log it (human-readable)
    log(f"❌ Error in {context}: {error_type}: {error_msg}")

    # 2. Structured log (JSON)
    structured_log(
        component=context,
        operation="error_handler",
        status="failure",
        error_type=error_type,
        error_msg=error_msg,
        extra={"traceback": tb_str[-500:]},
    )

    # 3. Attempt self-healing
    if attempt_healing:
        healed = _attempt_self_healing(context, "runtime", error_type, error_msg)
        if healed:
            log(f"🔧 Self-healing applied for {context}")

    # 4. Notify monitor
    if notify:
        _notify_monitor(context, "error_handler", error_type, error_msg)

    # 5. Root cause analysis
    root_cause = _guess_root_cause(error_type, error_msg)

    # 6. Alert user (only for severe errors)
    severe_keywords = ["critical", "fatal", "crash", "unhandled", "oom", "memory"]
    if any(kw in error_msg.lower() for kw in severe_keywords):
        _send_failure_alert(context, "severe_error", error_type, error_msg)

    return f"❌ Error in {context}: {error_type}: {error_msg} | Root cause: {root_cause}"
