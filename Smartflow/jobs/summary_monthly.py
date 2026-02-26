from core.performance import load_daily
from services.llm import ask_llm
from services.telegram import send_telegram_message


def run_monthly_talktime_summary():

    data = load_daily()[-30:]

    text = "\n".join([str(d) for d in data])

    prompt = f"""
You are a senior operations strategist.

Below is 30 days talktime automation logs:

{text}

Provide:
1. Operational growth
2. Performance trend
3. Risk patterns
4. Strategic improvements
"""

    report = ask_llm(prompt)

    send_telegram_message(
        f"📈 Monthly Talktime Strategic Report\n\n{report}"
    )