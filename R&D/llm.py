import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

PRIMARY_MODEL = "mistral:7b"
FALLBACK_MODEL = "qwen2.5:7b-instruct-q4_K_M"


def call_model(model, prompt):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7
            }
        }
    )

    return response.json()


def ask_llm(prompt):

    # 1️ Try Primary Model
    try:
        print(f"\nUsing Primary Model: {PRIMARY_MODEL}")
        data = call_model(PRIMARY_MODEL, prompt)

        if "response" in data:
            return data["response"]
        else:
            raise Exception(f"Primary model error: {data}")

    except Exception as e:
        print(f"Primary model failed: {e}")

    # 2️ Try Fallback Model
    try:
        print(f"\nSwitching to Fallback Model: {FALLBACK_MODEL}")
        data = call_model(FALLBACK_MODEL, prompt)

        if "response" in data:
            return data["response"]
        else:
            raise Exception(f"Fallback model error: {data}")

    except Exception as e:
        print(f"Fallback model failed: {e}")
        return "LLM SYSTEM FAILURE"