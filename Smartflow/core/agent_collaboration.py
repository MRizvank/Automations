from services.llm import call_model, PRIMARY_MODEL, FALLBACK_MODEL

def get_second_opinion(prompt):

    primary_response = call_model(PRIMARY_MODEL, prompt)
    fallback_response = call_model(FALLBACK_MODEL, prompt)

    return {
        "primary_model_response": primary_response.get("response", ""),
        "fallback_model_response": fallback_response.get("response", "")
    }