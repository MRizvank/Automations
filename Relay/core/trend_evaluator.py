import json
from services.llm_service import ask_llm

def evaluate_trends(articles):

    prompt = f"""
Analyze the following tech/AI market updates.

Return STRICT JSON:

{{
  "top_trend": "",
  "technical_relevance_to_relay": "",
  "business_opportunity": "",
  "implementation_complexity": "low/medium/high",
  "recommended_action": ""
}}

Articles:
{json.dumps(articles, indent=2)}
"""

    response = ask_llm([
        {"role": "user", "content": prompt}
    ])

    try:
        return json.loads(response)
    except:
        return {
            "error": "Failed to parse LLM response",
            "raw": response
        }