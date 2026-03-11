# agents/planner.py

import requests
import json
import re

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"

SYSTEM_PROMPT = """
You are a backend engineering agent.

Available tools:
1. test_api(method, url, headers=None, body=None)
2. modify_file(path, content)
3. execute_python(code)
4. list_files(directory=".")
5. read_file(path)
6. search_files(query, directory=".")

Respond ONLY in JSON format:

{
  "tool": "tool_name",
  "arguments": { ... }
}

No explanation.
"""


def extract_json(text: str):
    """
    Extract last valid JSON object from text.
    Handles cases where LLM adds extra text or preamble.
    """
    # Try to find content between first { and last }
    start = text.find('{')
    end = text.rfind('}')
    
    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON block found in LLM response")
        
    json_str = text[start:end+1]
    
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        # Try a more aggressive regex if simple slicing fails
        match = re.search(r"(\{.*\})", text, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise


def create_plan(goal: str):

    print("🧠 Sending goal to LLM...")
    print("Goal:", goal)

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": goal}
                ],
                "temperature": 0.2,
                "stream": False  # 🔥 IMPORTANT FIX
            },
            timeout=120
        )

        response.raise_for_status()

    except requests.RequestException as e:
        print("❌ Failed to connect to Ollama")
        raise e

    try:
        data = response.json()
    except Exception:
        print("❌ Ollama returned invalid JSON response")
        print("Raw response:")
        print(response.text)
        raise

    if "message" not in data:
        print("❌ Unexpected Ollama response format")
        print(data)
        raise ValueError("Invalid Ollama format")

    content = data["message"]["content"]

    print("📥 Raw LLM Output:")
    print(content)

    try:
        plan = extract_json(content)
        print("✅ Parsed JSON Plan:")
        print(plan)
        return plan

    except Exception as e:
        print("❌ Failed to extract valid JSON from LLM output")
        print("LLM Content:")
        print(content)
        raise e