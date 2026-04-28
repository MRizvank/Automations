# agents/critic.py

from services.llm_service import ask_llm


def review_execution(result):
    print(f"🧐 Reviewing result: {str(result)[:100]}...")

    try:
        response = ask_llm([
            {"role": "system", "content": "You are a backend QA reviewer. Analyze the execution result and suggest next action."},
            {"role": "user", "content": str(result)}
        ], model_hint="critic")

        return response or "Critique failed."

    except Exception as e:
        print(f"❌ Critic failed: {e}")
        return str(e)