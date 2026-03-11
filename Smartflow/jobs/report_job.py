from core.performance import load_daily
from services.llm_service import ask_llm
from services.telegram_service import send_telegram_message


def _format_logs(data):
    """
    Convert raw log entries into structured readable format.
    """
    lines = []

    for entry in data:
        date = entry.get("date", "N/A")
        status = entry.get("status", "N/A")
        completed_at = entry.get("completed_at", "N/A")
        error = entry.get("error", "")

        if status == "Completed":
            lines.append(f"Date: {date} | Status: ✅ Completed | Finished: {completed_at}")
        else:
            lines.append(f"Date: {date} | Status: ❌ Failed | Error: {error}")

    return "\n".join(lines)


def run_monthly_talktime_summary():

    data = load_daily()

    if not data:
        send_telegram_message("No performance data available for monthly summary.")
        return

    last_30 = data[-30:]
    formatted_logs = _format_logs(last_30)

    prompt = f"""
You are a senior operations strategist.

Below are last 30 days talktime automation logs:

{formatted_logs}

Provide:
1. Operational growth analysis
2. Performance trend summary
3. Risk patterns
4. Strategic improvements
Keep it concise and executive-level.
"""

    try:
        report = ask_llm(prompt)
    except Exception as e:
        send_telegram_message(f"LLM error during monthly summary: {str(e)}")
        return

    send_telegram_message(
        f"📈 Monthly Talktime Strategic Report\n\n{report}"
    )


def run_weekly_talktime_summary():

    data = load_daily()

    if not data:
        send_telegram_message("No performance data available for weekly summary.")
        return

    last_7 = data[-7:]
    formatted_logs = _format_logs(last_7)

    prompt = f"""
You are a call center performance analyst.

Below are last 7 days talktime automation logs:

{formatted_logs}

Analyze:
1. Operational consistency
2. Risk signals
3. Performance stability
4. Improvement suggestions
Keep it concise and actionable.
"""

    try:
        report = ask_llm(prompt)
    except Exception as e:
        send_telegram_message(f"LLM error during weekly summary: {str(e)}")
        return

    send_telegram_message(
        f"📊 Weekly Talktime Performance Report\n\n{report}"
    )