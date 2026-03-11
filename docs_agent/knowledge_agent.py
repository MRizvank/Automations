import json
import requests
import os

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b-instruct-q4_K_M"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_FILE = os.path.join(BASE_DIR, "docs_agent", "output", "structured_docs.json")


def load_docs():
    if not os.path.exists(DOCS_FILE):
        print("⚠ structured_docs.json not found")
        return []

    with open(DOCS_FILE, "r", encoding="utf-8") as f:
        content = f.read().strip()

        if not content:
            print("⚠ structured_docs.json is empty")
            return []

        return json.loads(content)


def build_context(docs):
    return f"""
You are a Smartflo API assistant.

Use ONLY the provided documentation below.
If information is not present, say: "Not found in documentation."

Documentation:
{json.dumps(docs, indent=2)}
"""


def ask_question(question):

    docs = load_docs()

    if not docs:
        print("⚠ No documentation loaded.")
        return

    system_prompt = build_context(docs)

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            "temperature": 0.1,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    result = response.json()

    print("\nAnswer:\n")
    print(result["message"]["content"])


if __name__ == "__main__":
    while True:
        q = input("\nAsk about API (type exit to quit): ")
        if q.lower() == "exit":
            break
        ask_question(q)