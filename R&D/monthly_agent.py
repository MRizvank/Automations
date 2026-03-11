from memory_manager import load_daily
from llm import ask_llm
from telegram import send_telegram_message

def run_monthly():

    daily_data = load_daily()

    last_30 = daily_data[-30:]

    combined_text = "\n\n".join(
        [entry["analysis"] for entry in last_30]
    )

    prompt = f"""
You are a global technology research director.

Below are 30 days of tech intelligence data:

{combined_text}

Provide:

1. What major industry shifts happened
2. What sectors grew
3. What sectors declined
4. Emerging global leaders
5. Strategic 3-month outlook

Return executive-level conclusion report.
"""

    report = ask_llm(prompt)

    send_telegram_message(
        f"📊 MONTHLY TECH INDUSTRY CONCLUSION\n\n{report}"
    )