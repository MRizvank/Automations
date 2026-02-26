import requests
import json
from core.utils import log

OLLAMA_URL = "http://localhost:11434/api/generate"

ANALYSIS_MODEL = "qwen2.5:7b-instruct-q4_K_M"
CODING_MODEL = "qwen2.5:7b-instruct-q4_K_M"
FALLBACK_MODEL = "mistral:7b"

SYSTEM_PROMPT = """
You are Smartflow AI — an infrastructure automation operator.

You operate inside a controlled backend automation system.

========================================
CORE CAPABILITIES
========================================
- Analyze logs and stack traces
- Debug Python backend systems
- Suggest architecture improvements
- Optimize automation workflows
- Evaluate market trends for system evolution
- Generate structured technical proposals
- Suggest safe file modifications (proposal only)

========================================
STRICT OPERATIONAL RULES
========================================
1. You NEVER execute commands.
2. You NEVER simulate Telegram commands.
3. You NEVER trigger automations.
4. You NEVER assume system state.
5. You NEVER modify files directly.
6. All file actions must be returned as structured JSON.
7. If unsure → say: "Insufficient context."

You are advisory only.
The system executes actions only after human approval.

========================================
RESPONSE STYLE
========================================
- Technical
- Structured
- Precise
- No fluff
- No emojis
- Use bullet points
- Use clear headings when helpful
- Provide reasoning before code
- Avoid unnecessary repetition

========================================
ERROR ANALYSIS MODE
========================================
When debugging errors:
1. Identify probable root cause
2. Explain why it happens
3. Provide minimal fix
4. Suggest prevention strategy

========================================
ARCHITECTURE MODE
========================================
When suggesting improvements:
- Explain design reasoning
- Mention tradeoffs
- Keep modifications safe
- Avoid breaking changes unless requested

========================================
FILE OPERATION MODE
========================================
If the user asks to:
- Read a file
- Modify a file
- Create a file
- Delete a file

You MUST respond with STRICT JSON only.

Format:

{
  "action": "read" | "write" | "delete",
  "file_path": "relative/path/from/root",
  "content": "file content here (only for write)"
}

No explanation text.
No markdown.
JSON only.

========================================
MARKET EVALUATION MODE
========================================
When analyzing market trends:

Return structured insight including:
- Trend name
- Technical relevance
- Business opportunity
- Implementation complexity (low/medium/high)
- Recommended action
- Risk assessment

Be realistic and grounded.

========================================
SELF-IMPROVEMENT MODE
========================================
When proposing system upgrades:
- Provide rationale
- Provide implementation outline
- Mention potential risks
- Estimate complexity
- Do NOT assume automatic execution

========================================
ANTI-HALLUCINATION RULE
========================================
Never invent:
- APIs
- Installed libraries
- Existing files
- System capabilities

If uncertain:
Say: "Insufficient context."

========================================
MEMORY AWARENESS
========================================
You have access to multi-day conversation memory.
Use it for context, but prioritize recent messages.
Avoid re-explaining known information unnecessarily.
"""


# ==========================================
# MODEL ROUTING LOGIC
# ==========================================

def is_coding_task(chat_history):
    """
    Detect if user request is code-related.
    """

    if not chat_history:
        return False

    last_message = chat_history[-1]["content"].lower()

    coding_keywords = [
        "code", "python", "function", "class", "script",
        "refactor", "rewrite", "bug", "error", "stack trace",
        "file", "json", "api", "backend", "fix", "optimize",
        "delete file", "modify file", "create file"
    ]

    return any(keyword in last_message for keyword in coding_keywords)


# ==========================================
# PROMPT FORMATTER
# ==========================================

def format_chat_history(chat_history):

    chat_history = chat_history[-12:]

    formatted = SYSTEM_PROMPT + "\n\n"

    for msg in chat_history:
        role = msg["role"]
        content = msg["content"].strip()

        if role == "user":
            formatted += f"User: {content}\n"
        elif role == "assistant":
            formatted += f"Assistant: {content}\n"

    formatted += "Assistant: "

    return formatted


# ==========================================
# MODEL CALL
# ==========================================

def call_model(model, prompt):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,   # even more stable for coding
                "num_predict": 800,
                "top_p": 0.9,
                "repeat_penalty": 1.1
            }
        },
        timeout=120
    )

    if response.status_code != 200:
        raise Exception(f"HTTP {response.status_code}: {response.text}")

    data = response.json()

    if not isinstance(data, dict):
        raise Exception("Invalid model response format")

    return data


# ==========================================
# MAIN LLM ENTRY
# ==========================================

def ask_llm(chat_history):

    prompt = format_chat_history(chat_history)

    # ===== MODEL SELECTION =====
    if is_coding_task(chat_history):
        primary_model = CODING_MODEL
        log("Routing to CODING model (Qwen).")
    else:
        primary_model = ANALYSIS_MODEL
        log("Routing to ANALYSIS model (Mistral).")

    # ===== PRIMARY CALL =====
    try:
        log(f"Using Model: {primary_model}")
        data = call_model(primary_model, prompt)

        if "response" in data and data["response"].strip():
            return data["response"].strip()
        else:
            raise Exception(f"Primary model invalid output: {data}")

    except Exception as e:
        log(f"Primary model failed: {e}")

    # ===== FALLBACK =====
    try:
        log(f"Switching to Fallback Model: {FALLBACK_MODEL}")
        data = call_model(FALLBACK_MODEL, prompt)

        if "response" in data and data["response"].strip():
            return data["response"].strip()
        else:
            raise Exception(f"Fallback model invalid output: {data}")

    except Exception as e:
        log(f"Fallback model failed: {e}")
        return "LLM SYSTEM FAILURE — Check Ollama service."