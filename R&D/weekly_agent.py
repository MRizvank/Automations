from memory_manager import load_daily
from llm import ask_llm
from telegram import send_telegram_message

def run_weekly():

    daily_data = load_daily()

    last_7 = daily_data[-7:]

    combined_text = "\n\n".join(
        [entry["analysis"] for entry in last_7]
    )

    prompt = f"""
You are a global technology intelligence strategist.

Below are last 7 days of tech intelligence reports:

{combined_text}

Analyze:

1. Repeating trends
2. Acceleration patterns
3. Market shifts
4. Investment signals
5. Strategic opportunities

Return structured weekly report.
"""

    report = ask_llm(prompt)

    send_telegram_message(
        f"📈 WEEKLY TECH INTELLIGENCE REPORT\n\n{report}"
    )