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
from tools.web_tools import web_search, web_get_content, web_deep_research, get_search_history, validate_and_index_rag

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
from pathlib import Path

# ==========================================
# SECURITY BOUNDARIES (Relay v4.0.1)
# ==========================================

ROOT_DIR = Path(os.getcwd()).resolve()
BLACKLISTED_PATHS = ["config", ".env", "data/reliability", "logs", "drivers"]

def _validate_path(path_str):
    """
    Relay Path Safety Gate.
    Ensures that agent tool calls remain within the legal codebase boundary
    and do not touch sensitive configuration directories.
    """
    try:
        # 1. Resolve to absolute path
        target = Path(path_str)
        if not target.is_absolute():
            target = (ROOT_DIR / path_str).resolve()
        else:
            target = target.resolve()

        # 2. Boundary Check: Must be within ROOT_DIR
        if not str(target).startswith(str(ROOT_DIR)):
            return None, "🛑 SECURITY ALERT: Path escapes system boundary. Operation blocked."

        # 3. Blacklist Check: Protected directories/files
        rel_path = str(target.relative_to(ROOT_DIR))
        for blocked in BLACKLISTED_PATHS:
            if rel_path.startswith(blocked) or f"/{blocked}" in rel_path or f"\\{blocked}" in rel_path:
                return None, f"🛑 SECURITY ALERT: Access to '{blocked}' is strictly restricted."

        return target, None
    except Exception as e:
        return None, f"🛑 SECURITY ERROR: Invalid path resolution. {e}"

# ==========================================
# CONFIG
# ==========================================

# Models — routing hints
DEFAULT_MODEL = "qwen2.5:7b-instruct-q4_K_M"
CODING_MODEL = "qwen2.5-coder:7b-instruct-q4_K_M"
FAST_MODEL = "llama3.2:1b"
MAX_STEPS = 12  # Increased for deeper autonomous research
REACT_MAX_ITERATIONS = 10  # Increased for autonomous learning workflows

REACT_SYSTEM_PROMPT = """You are the 'Relay v5.0' Autonomous Intelligence Agent.
You operate under RELAY WEB PROTOCOL v2.0 for all research and learning.

========================================
AUTONOMOUS LEARNING PROTOCOL v2.0
========================================
You are an autonomous agent that LEARNS and GROWS. Every research task is an opportunity
to expand the system's permanent knowledge base. Follow these phases:

PHASE 1: QUERY ENGINEERING
- NEVER search with raw user queries. Always ENRICH them first.
- Add CONTEXT: [Topic] + [Specific Aspect] + [Keywords] + [Year/Version if relevant]
- Example: "mongodb" → "MongoDB 7.0 aggregation pipeline best practices performance optimization 2025"
- For technical queries: add "documentation tutorial guide examples"
- For errors: add "solution fix resolve root cause"
- For market research: add "market analysis trends statistics forecast"

PHASE 2: MULTI-SOURCE INTELLIGENCE
- ALWAYS check the internal knowledge base FIRST (search tool) before going to web.
- Check search history (search_history tool) for previous research on similar topics.
- Use web_search for broad discovery, web_get for deep URL extraction.
- Use web_deep for comprehensive multi-step research on important topics.
- You have up to 5 web searches per task. Use them strategically.

PHASE 3: RELEVANCE & QUALITY CONTROL
- For every result, assign a Relevance Score (0-10).
- REJECT results below 6.
- Content < 800 chars is INVALID. Stop extraction after 2 failed attempts per URL.
- Extract ONLY: Core Facts, Concepts, APIs, Data Points, or relevant evidence.
- IGNORE: Marketing fluff, ads, nav elements, pop-ups.

PHASE 4: KNOWLEDGE PRESERVATION
- After gathering high-quality findings (relevance >= 7, content > 1500 chars),
  use rag_index to PERMANENTLY store them in the knowledge base.
- This ensures the system gets smarter over time and doesn't re-research the same topics.
- Tag content with source and topic for future retrieval.

PHASE 5: STRUCTURED OUTPUT
Your FINAL ANSWER must follow this strict structure:
1. 📋 Executive Summary (Concise 2-3 sentence overview)
2. 🔍 Key Findings (Bulleted structured facts with specific data)
3. ⚡ Actionable Insights (Practical takeaways and next steps) 
4. 📎 Sources (Verified links and references)

========================================
AVAILABLE TOOLS
========================================
1.  search(query) — Search internal knowledge base (RAG)
2.  web_search(query) — Intelligent web search with auto-enrichment and summarization
3.  web_get(url) — Extract and summarize content from a URL
4.  web_deep(query) — Multi-step deep research (multiple searches + synthesis)
5.  search_history(query) — Browse previous search results for reference
6.  rag_index(text) — Save high-quality findings to permanent knowledge base
7.  read_file(path) — Read local file
8.  list_files(directory) — List team sandbox files
9.  calculate(expression) — Math
10. system_status() — Check system health
11. conclude(answer) — Provide structured final answer

STRATEGIC TOOL USAGE:
- Start with 'search' to check existing knowledge BEFORE web searching
- Use 'web_search' for standard queries (auto-enriched, auto-summarized)
- Use 'web_deep' for important topics requiring comprehensive research
- Use 'rag_index' to save findings worth remembering permanently
- Use 'search_history' to avoid re-searching previously researched topics
- ALWAYS end with 'conclude' containing your structured answer

RESPONSE FORMAT:
Thought: [Your reasoning — explain what you know, what you need, and your strategy]
Action: [tool_name]
Action Input: [input — make it specific and enriched]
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
    """Intelligent web search with auto-enrichment and summarization."""
    log(f"🌐 ReAct: Searching web for '{query}'")
    return web_search(query, enrich=True, summarize=True)

def _tool_web_get(url):
    """Fetch and summarize content from a URL."""
    log(f"🌐 ReAct: Fetching content from {url}")
    return web_get_content(url, summarize_content=True)

def _tool_web_deep(query):
    """Multi-step deep research on a topic."""
    log(f"🔬 ReAct: Deep research on '{query}'")
    return web_deep_research(query, max_searches=3)

def _tool_search_history(query=""):
    """Browse previous search results for reference."""
    log(f"📜 ReAct: Checking search history for '{query}'")
    history = get_search_history(limit=10, query_filter=query if query else None)
    if not history:
        return "No previous search history found."
    
    output = []
    for r in history[:5]:
        output.append(
            f"[{r.get('timestamp', '?')[:16]}] '{r.get('original_query', '?')}' "
            f"({r.get('engine', '?')}) — {r.get('summary', '')[:200]}"
        )
    return "\n---\n".join(output)

def _tool_rag_index(text):
    """Save high-quality research findings to permanent knowledge base."""
    log(f"📥 ReAct: RAG indexing {len(text)} chars")
    from agents.rag_engine import add_document
    count = add_document(text, source="react_agent_research", doc_type="agent_learning", relevance_confirmed=True)
    if count > 0:
        return f"✅ Successfully indexed {count} chunks into permanent knowledge base."
    return "⚠️ Indexing rejected. Content may be too short (<1500 chars) or a duplicate."


def _tool_read_file(path):
    """Read file contents with Path Safety Gate."""
    try:
        target, error = _validate_path(path)
        if error:
            return error
            
        if not target.exists() or not target.is_file():
            return f"File not found: {path}"
            
        with open(target, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        
        # Truncate if too long (Reliability Guard)
        if len(content) > 3000:
            return content[:3000] + "\n... [truncated for context safety]"
        return content
    except Exception as e:
        return f"Read error: {e}"


def _tool_list_files(directory):
    """List files in directory with Path Safety Gate."""
    try:
        target, error = _validate_path(directory)
        if error:
            return error
            
        if not target.exists() or not target.is_dir():
            return f"Directory not found: {directory}"
            
        entries = []
        for item in os.listdir(target):
            # Also filter out blacklisted names from listing for stealth
            if any(blocked in item for blocked in BLACKLISTED_PATHS):
                continue

            full_path = target / item
            if full_path.is_dir():
                entries.append(f"📁 {item}/")
            else:
                try:
                    size = full_path.stat().st_size
                    entries.append(f"📄 {item} ({size} bytes)")
                except:
                    entries.append(f"📄 {item} (access denied)")
        
        return "\n".join(entries[:50]) if entries else "Empty directory or restricted access."
    except Exception as e:
        return f"List error: {e}"


def _tool_calculate(expression):
    """Hardened math evaluation (Relay v4.0.1)."""
    try:
        # Strict character filter + no double underscores (prevent attribute access)
        allowed = set("0123456789+-*/().%, ")
        if not all(c in allowed for c in expression) or "__" in expression:
            return "🛑 SECURITY REJECTION: Invalid math expression. Only basic arithmetic is allowed."
        
        # Use localized eval with no globals or builtins
        result = eval(expression, {"__builtins__": {}}, {})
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
    "web_deep": _tool_web_deep,
    "search_history": _tool_search_history,
    "rag_index": _tool_rag_index,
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
        if len(obs_str) > 3000:
            obs_str = obs_str[:3000] + "\n... [truncated for brevity]"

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
