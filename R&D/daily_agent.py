from datetime import datetime
from news_fetcher import fetch_hackernews
from prompts import build_trend_prompt
from llm import ask_llm
from memory_manager import save_daily
from telegram import send_telegram_message


def run_daily():

    print("Fetching news...")
    news = fetch_hackernews()

    print("Building prompt...")
    prompt = build_trend_prompt(news)

    print("Analyzing with LLM...")
    analysis = ask_llm(prompt)

    today_entry = {
        "date": str(datetime.now()),
        "analysis": analysis
    }

    save_daily(today_entry)

    message = f"""
📊 DAILY TECH INTELLIGENCE REPORT
Date: {datetime.now().strftime("%Y-%m-%d")}

{analysis}
"""

    send_telegram_message(message)

    print("Daily report sent successfully.")


if __name__ == "__main__":
    run_daily()