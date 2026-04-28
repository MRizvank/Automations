# agents/planner.py

import json
from services.llm_service import ask_llm

def create_plan(goal: str):
    print(f"🧠 Planning goal: {goal}")

    try:
        # Use centralized LLM service instead of manual requests
        response = ask_llm([
            {"role": "user", "content": goal}
        ], model_hint="planner")

        if not response:
            raise ValueError("Empty response from planner")

        # Extract JSON from response (robustly handled in inner logic)
        try:
            # Look for JSON block
            import re
            match = re.search(r"(\{.*\})", response, re.DOTALL)
            if match:
                plan = json.loads(match.group(1))
                print("✅ Parsed JSON Plan")
                return plan
            raise ValueError("No JSON block found")
        except json.JSONDecodeError:
            print(f"❌ Failed to parse plan: {response}")
            raise

    except Exception as e:
        print(f"❌ Planner failed: {e}")
        raise e