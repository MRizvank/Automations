# agents/critic.py

import requests
import json
import re

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"


def extract_json(text: str):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    return text


def review_execution(result):

    print("🧠 Sending execution result to Critic LLM...")
    print("Execution Result:", result)

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a backend QA reviewer. Analyze the execution result and suggest next action in JSON format."
                },
                {
                    "role": "user",
                    "content": str(result)
                }
            ],
            "temperature": 0.2,
            "stream": False  # 🔥 IMPORTANT
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    content = data["message"]["content"]

    print("📥 Critic Raw Output:")
    print(content)

    return content