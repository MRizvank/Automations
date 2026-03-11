# agents/react_agent.py
# ReAct Agent — Reasoning + Acting Loop
# Implements: Thought → Action → Observation → Thought cycle
# 🛡️ Enhanced with Reliability Governor: iteration guard, LLM guard, safe_execute

import json
import time
import requests
import os
from core.logger import log
from services.llm_service import ask_llm
from agents.rag_engine import search as rag_search, build_context, add_document
from agents.adaptive_learning import (
    record_interaction, record_error, learn_pattern
)
from tools.web_tools import web_search, web_get_content

# 🛡️ Reliability imports
from core.reliability import (
    safe_execute,
    IterationGuard,
    llm_guard,
    structured_log,
    validate_tool_schema,
    validate_llm_response,
    agent_spawn_guard,
    agent_spawn_release,
    ConcurrencyGuard,
)
from core.observability import metrics_collector
from core.circuit_breaker import ollama_breaker

# ==========================================
# CONFIG
# ==========================================

# Models — routing hints
DEFAULT_MODEL = "qwen2.5:7b-instruct-q4_K_M"
CODING_MODEL = "qwen2.5-coder:7b-instruct-q4_K_M"
FAST_MODEL = "llama3.2:1b"
MAX_STEPS = 8  # Maximum reasoning steps before forced conclusion
REACT_MAX_ITERATIONS = 5  # Reliability governor limit

REACT_SYSTEM_PROMPT = """You are the 'Relay v4.0' ReAct (Reasoning + Acting) Agent.

SYSTEM CONTEXT:
- You operate the Relay Autonomous Intelligence Engine.
- Do not ask for version numbers or system details; you are v3.2.
- Environment: Windows.
- If context is missing, use search() or list_files() to find it yourself.
- Be decisive. Execute research first, ask for feedback only when stuck.

========================================
AVAILABLE TOOLS
========================================
You have these tools at your disposal:

1. search(query) — Search the knowledge base for relevant information
2. web_search(query) — Search the internet for real-time information
3. web_get(url) — Extract text content from a specific web page
4. read_file(path) — Read a file from the filesystem
5. list_files(directory) — List files in a directory
6. calculate(expression) — Evaluate a math expression
7. system_status() — Check current system health
8. conclude(answer) — Provide the final answer

========================================
RESPONSE FORMAT
========================================
You MUST respond in this exact format for EACH step:

Thought: [Your reasoning about what to do next]
Action: [tool_name]
Action Input: [input for the tool]

OR, when you have enough information:

Thought: [Your final reasoning]
Action: conclude
Action Input: [Your final answer]

========================================
RULES
========================================
- Always start with a Thought
- One action per step
- Use search() before web_search() when possible
- Be proactive: if a question is vague, look for recent logs or files to infer the context.
- Conclude when you have sufficient information
- Never fabricate tool outputs
"""


# ==========================================
# TOOL IMPLEMENTATIONS
# ==========================================

def _tool_search(query):
    """RAG-powered knowledge search."""
    results = rag_search(query, top_k=3)
    if not results:
        return "No relevant documents found in knowledge base."
    
    output = []
    for r in results:
        output.append(f"[Score: {r['score']}] {r['source']}\n{r['text'][:300]}")
    return "\n---\n".join(output)


def _tool_web_search(query):
    """Web search using DuckDuckGo."""
    log(f"🌐 ReAct: Searching web for '{query}'")
    return web_search(query)

def _tool_web_get(url):
    """Fetch content from a URL."""
    log(f"🌐 ReAct: Fetching content from {url}")
    return web_get_content(url)


def _tool_read_file(path):
    """Read file contents."""
    try:
        # Resolve relative paths within Relay
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd(), path)
        
        if not os.path.exists(path):
            return f"File not found: {path}"
            
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        
        # Truncate if too long
        if len(content) > 3000:
            return content[:3000] + "\n... [truncated]"
        return content
    except Exception as e:
        return f"Read error: {e}"


def _tool_list_files(directory):
    """List files in directory."""
    try:
        if not os.path.isabs(directory):
            directory = os.path.join(os.getcwd(), directory)
            
        if not os.path.exists(directory):
            return f"Directory not found: {directory}"
            
        entries = []
        for item in os.listdir(directory):
            full_path = os.path.join(directory, item)
            if os.path.isdir(full_path):
                entries.append(f"📁 {item}/")
            else:
                size = os.path.getsize(full_path)
                entries.append(f"📄 {item} ({size} bytes)")
        
        return "\n".join(entries[:30]) if entries else "Empty directory."
    except Exception as e:
        return f"List error: {e}"


def _tool_calculate(expression):
    """Safe math evaluation."""
    try:
        # Only allow safe math operations
        allowed = set("0123456789+-*/().% ")
        if not all(c in allowed for c in expression):
            return "Invalid expression. Only basic math allowed."
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"


def _tool_system_status():
    """Get current system health."""
    try:
        from agents.system_monitor import quick_status, format_status_message
        status = quick_status()
        return format_status_message(status)
    except Exception as e:
        return f"Status check error: {e}"


TOOLS = {
    "search": _tool_search,
    "web_search": _tool_web_search,
    "web_get": _tool_web_get,
    "read_file": _tool_read_file,
    "list_files": _tool_list_files,
    "calculate": _tool_calculate,
    "system_status": _tool_system_status,
}


# ==========================================
# ReAct CORE LOOP
# ==========================================

def parse_react_response(text):
    """Parse a Thought/Action/Action Input triple from LLM output."""
    thought = ""
    action = ""
    action_input = ""

    # Normalize response (sometimes LLMs put additional text)
    text = text.strip()
    
    # Try to find blocks
    lines = text.split("\n")
    for i, line in enumerate(lines):
        line = line.strip()
        l_lower = line.lower()
        if l_lower.startswith("thought:"):
            thought = line.split(":", 1)[1].strip()
        elif l_lower.startswith("action:"):
            action = line.split(":", 1)[1].strip().lower()
            # Clean action name (remove trailing punctuation or quotes)
            action = action.strip('\'"`: .')
        elif l_lower.startswith("action input:"):
            # Input might be multi-line in some models
            action_input = line.split(":", 1)[1].strip()
            # Look ahead if next lines don't start with keywords
            j = i + 1
            while j < len(lines):
                next_line = lines[j].strip()
                if not any(next_line.lower().startswith(k) for k in ["thought:", "action:", "observation:"]):
                    if next_line:
                        action_input += "\n" + next_line
                    j += 1
                else:
                    break

    # Robustness: if no action but contains conclude/final answer
    if not action and ("conclude" in text.lower() or "final answer:" in text.lower()):
        action = "conclude"
        if "final answer:" in text.lower():
            action_input = text.split("final answer:", 1)[1].strip()
        else:
            action_input = text

    return thought, action, action_input


# Local react_step is now handled by the unified services.llm_service
# (Removed to prevent redundancy and leverage specialized model routing)


def run_react(goal, model=None, max_steps=None, chat_id=None):
    """
    Execute a full ReAct loop for a given goal.
    🛡️ Protected by: IterationGuard, Agent Spawn Guard, Safe Execute
    
    Args:
        goal: The user's objective
        model: LLM model to use (defaults to adaptive selection)
        max_steps: Maximum reasoning steps
        chat_id: Optional Telegram chat_id for progress updates
        
    Returns:
        dict with 'answer', 'steps', 'success'
    """
    # 🛡️ Agent spawn guard — prevent recursive spawning
    if not agent_spawn_guard("react_agent"):
        return {
            "answer": "⚠️ ReAct agent spawn limit reached. Blocked to prevent recursion.",
            "steps": [],
            "total_steps": 0,
            "elapsed_s": 0,
            "model": model or DEFAULT_MODEL,
            "success": False,
        }

    try:
        return _run_react_inner(goal, model, max_steps, chat_id)
    finally:
        agent_spawn_release("react_agent")


def _run_react_inner(goal, model, max_steps, chat_id):
    """Inner ReAct loop with full reliability protection."""
    
    if model is None:
        # Adaptive model selection
        try:
            from agents.system_monitor import quick_status
            status = quick_status()
            if status["tier"] in ["degraded", "critical"]:
                model = FAST_MODEL
            else:
                model = DEFAULT_MODEL
        except:
            model = DEFAULT_MODEL

    if max_steps is None:
        max_steps = MAX_STEPS

    # 🛡️ Apply iteration guard (use the lower of max_steps and REACT_MAX_ITERATIONS for safety)
    effective_max = min(max_steps, REACT_MAX_ITERATIONS) if max_steps <= MAX_STEPS else max_steps
    guard = IterationGuard("react_agent", max_iterations=effective_max)

    log(f"🔄 ReAct Agent starting: {goal}")
    start_time = time.time()

    # Build initial prompt with RAG context
    rag_context, _ = build_context(goal, top_k=3)
    
    scratchpad = ""
    steps = []
    
    if rag_context:
        scratchpad += f"\n[Relevant Knowledge]\n{rag_context}\n\n"

    for step_num in range(1, effective_max + 1):

        # 🛡️ Iteration guard check
        if not guard.can_continue():
            log(f"⚠️ ReAct iteration guard triggered at step {step_num}")
            # Notify system_monitor
            structured_log(
                component="react_agent",
                operation="iteration_guard",
                status="limit_reached",
                extra={"step": step_num, "goal": goal[:100]},
            )
            break

        guard.tick()
        metrics_collector.record_agent_step("react_agent")

        log(f"  Step {step_num}/{effective_max}")

        # Build prompt
        prompt = (
            f"{REACT_SYSTEM_PROMPT}\n\n"
            f"Goal: {goal}\n\n"
            f"{scratchpad}"
            f"Step {step_num}:\n"
        )

        # Get LLM response via centralized service (unifies model routing)
        try:
            # We wrap the scratchpad in a single system message for ReAct
            raw = ask_llm([
                {"role": "system", "content": prompt}
            ], model_hint="developer" if "coder" in model.lower() or "developer" in goal.lower() else "default")
        except Exception as e:
            log(f"  ❌ ask_llm failed at step {step_num}: {e}")
            raw = None
        if not raw:
            log(f"  ❌ LLM returned empty response at step {step_num}")
            structured_log(
                component="react_agent",
                operation="step_execution",
                status="failure",
                extra={"step": step_num, "reason": "empty_llm_response"},
            )
            break

        # 🛡️ Validate LLM response
        valid, reason = validate_llm_response(raw)
        if not valid:
            log(f"  ⚠️ Invalid LLM response at step {step_num}: {reason}")
            structured_log(
                component="react_agent",
                operation="response_validation",
                status="failure",
                extra={"step": step_num, "reason": reason},
            )
            break

        thought, action, action_input = parse_react_response(raw)

        step_record = {
            "step": step_num,
            "thought": thought,
            "action": action,
            "action_input": action_input,
            "observation": "",
        }

        # Check for conclusion
        if action == "conclude":
            step_record["observation"] = "[CONCLUDED]"
            steps.append(step_record)
            
            elapsed = round(time.time() - start_time, 2)
            log(f"✅ ReAct concluded in {step_num} steps ({elapsed}s)")
            
            # Learn from this interaction
            learn_pattern("react_goals", goal[:100], {
                "steps_taken": step_num,
                "model": model,
                "elapsed_s": elapsed,
            })
            record_interaction("react_agent", goal, action_input, elapsed, model, True)

            structured_log(
                component="react_agent",
                operation="react_loop",
                status="success",
                latency_ms=round(elapsed * 1000),
                extra={"steps": step_num, "model": model, "goal": goal[:100]},
            )
            
            return {
                "answer": action_input,
                "steps": steps,
                "total_steps": step_num,
                "elapsed_s": elapsed,
                "model": model,
                "success": True,
            }

        # 🛡️ Validate tool schema before execution
        valid, reason = validate_tool_schema(action, None)
        if not valid:
            log(f"  ⚠️ Invalid tool schema: {reason}")
            step_record["observation"] = f"Tool validation failed: {reason}"
            steps.append(step_record)
            continue

        # Execute tool (wrapped in safe_execute)
        if action in TOOLS:
            tool_start = time.time()
            try:
                observation = safe_execute(
                    TOOLS[action], action_input,
                    component="react_agent",
                    operation=f"tool_{action}",
                    max_retries=1,
                    fallback_value=f"Tool '{action}' failed after retries.",
                    notify=False,  # Don't flood alerts for individual tool calls
                )
                tool_latency = round((time.time() - tool_start) * 1000)
                metrics_collector.record_operation("react_agent", f"tool_{action}", True, tool_latency)
            except Exception as e:
                observation = f"Tool error: {e}"
                record_error("react_agent", f"tool_{action}", str(e))
                tool_latency = round((time.time() - tool_start) * 1000)
                metrics_collector.record_operation("react_agent", f"tool_{action}", False, tool_latency)
        else:
            observation = f"Unknown tool: '{action}'. Available: {list(TOOLS.keys())}"

        obs_str = str(observation)
        if len(obs_str) > 1500:
            obs_str = obs_str[:1500] + "\n... [truncated for brevity]"

        step_record["observation"] = obs_str
        steps.append(step_record)

        # Update scratchpad for next iteration
        scratchpad += (
            f"Step {step_num}:\n"
            f"Thought: {thought}\n"
            f"Action: {action}\n"
            f"Action Input: {action_input}\n"
            f"Observation: {obs_str}\n\n"
        )
        
        # Sliding Window: keep last ~4000 chars of scratchpad to prevent context blowup
        if len(scratchpad) > 6000:
            log(f"✂️ ReAct: Pruning scratchpad (length {len(scratchpad)})")
            # Keep header info if possible
            parts = scratchpad.split("\n\nStep ")
            if len(parts) > 3:
                scratchpad = parts[0] + "\n\n...[prior steps pruned]...\n\nStep " + "\n\nStep ".join(parts[-2:])

    # If we exhausted steps without concluding
    elapsed = round(time.time() - start_time, 2)

    # 🛡️ Determine if this was a guard-triggered stop
    if guard.partial_result_needed:
        log(f"⚠️ ReAct: Iteration guard returned partial result after {guard.current} steps ({elapsed}s)")
    else:
        log(f"⚠️ ReAct exhausted {effective_max} steps without conclusion ({elapsed}s)")
    
    record_interaction("react_agent", goal, "EXHAUSTED", elapsed, model, False)

    structured_log(
        component="react_agent",
        operation="react_loop",
        status="partial",
        latency_ms=round(elapsed * 1000),
        extra={"steps": len(steps), "model": model, "goal": goal[:100], "guard_triggered": guard.partial_result_needed},
    )
    
    # Try to extract best answer from the last thought
    last_thought = steps[-1]["thought"] if steps else "Unable to reach conclusion."
    
    return {
        "answer": f"[Partial] {last_thought}",
        "steps": steps,
        "total_steps": len(steps),
        "elapsed_s": elapsed,
        "model": model,
        "success": False,
    }


# ==========================================
# CONVENIENCE FUNCTIONS
# ==========================================

def ask_react(question):
    """Simple interface: ask a question, get a ReAct-powered answer."""
    result = run_react(question)
    return result["answer"]


def research_topic(topic, depth=5):
    """Deep research a topic using web + RAG + reasoning."""
    return run_react(
        f"Research the following topic thoroughly using web search and knowledge base: {topic}",
        max_steps=depth
    )
