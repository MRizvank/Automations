from core.performance import load_daily
from services.llm import ask_llm
from services.telegram import send_telegram_message


def run_weekly_talktime_summary():

    data = load_daily()[-7:]

    text = "\n".join([str(d) for d in data])

    prompt = f"""
You are a call center performance analyst.

Below is 7 days talktime automation logs:

{text}

Analyze:
1. Operational consistency
2. Risk signals
3. Performance stability
4. Improvement suggestions
"""

    report = ask_llm(prompt)

    send_telegram_message(
        f"📊 Weekly Talktime Performance Report\n\n{report}"
    )