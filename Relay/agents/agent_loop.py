# agents/agent_loop.py
# 🛡️ Enhanced with Reliability Governor: iteration guard, safe_execute, spawn guard
# 🏗️ Enhanced with Workspace Tools for full agent development capabilities

import json
from agents.planner import create_plan
from agents.critic import review_execution
from tools.api_tester import test_api
from tools.file_editor import modify_file
from tools.code_executor import execute_python
from tools.file_browser import list_files, read_file, search_files
from tools.workspace_tools import WORKSPACE_TOOLS, WORKSPACE_TOOL_SCHEMAS
from config.settings import MAX_AGENT_STEPS, AGENT_SAFE_MODE
from core.logger import log
from core.reliability import (
    safe_execute,
    IterationGuard,
    structured_log,
    validate_tool_schema,
    agent_spawn_guard,
    agent_spawn_release,
)
from core.observability import metrics_collector


# ==========================================
# TOOL EXECUTION LAYER
# ==========================================

def execute_tool(plan: dict):

    tool = plan.get("tool")
    args = plan.get("arguments", {})

    if not tool:
        return {"error": "No tool specified"}

    # 🛡️ Validate tool schema
    valid, reason = validate_tool_schema(tool, args)
    if not valid:
        structured_log(
            component="agent_loop",
            operation="tool_validation",
            status="failure",
            extra={"tool": tool, "reason": reason},
        )
        return {"error": f"Tool validation failed: {reason}"}

    try:
        if tool == "test_api":
            return safe_execute(
                test_api, component="agent_loop", operation="tool_test_api",
                max_retries=1, fallback_value={"error": "API test failed after retries"},
                **args,
            )

        if tool == "modify_file":
            if AGENT_SAFE_MODE:
                return {"error": "File modification blocked in SAFE MODE"}
            return safe_execute(
                modify_file, component="agent_loop", operation="tool_modify_file",
                max_retries=0, fallback_value={"error": "File modification failed"},
                **args,
            )

        if tool == "execute_python":
            if AGENT_SAFE_MODE:
                return {"error": "Code execution blocked in SAFE MODE"}
            return safe_execute(
                execute_python, component="agent_loop", operation="tool_execute_python",
                max_retries=0, fallback_value={"error": "Code execution failed"},
                **args,
            )

        if tool == "list_files":
            return safe_execute(
                list_files, component="agent_loop", operation="tool_list_files",
                max_retries=1, fallback_value={"error": "List files failed"},
                **args,
            )

        if tool == "read_file":
            return safe_execute(
                read_file, component="agent_loop", operation="tool_read_file",
                max_retries=1, fallback_value={"error": "Read file failed"},
                **args,
            )

        if tool == "search_files":
            return safe_execute(
                search_files, component="agent_loop", operation="tool_search_files",
                max_retries=1, fallback_value={"error": "Search files failed"},
                **args,
            )

        # 🏗️ Workspace Tools — agents can code, edit, test, stage, promote
        if tool in WORKSPACE_TOOLS:
            ws_func = WORKSPACE_TOOLS[tool]
            return safe_execute(
                ws_func, component="agent_loop", operation=f"tool_{tool}",
                max_retries=1, fallback_value={"error": f"Workspace tool '{tool}' failed after retries"},
                **args,
            )

        return {"error": f"Unknown tool: {tool}"}

    except Exception as e:
        structured_log(
            component="agent_loop",
            operation=f"tool_{tool}",
            status="failure",
            error_type=type(e).__name__,
            error_msg=str(e),
        )
        return {"error": str(e)}


# ==========================================
# AGENT LOOP
# ==========================================

def run_agent(initial_goal: str):

    # 🛡️ Spawn guard — prevent recursive agent spawning
    if not agent_spawn_guard("agent_loop"):
        log("🛑 Agent spawn limit reached. Blocked.")
        return

    try:
        _run_agent_inner(initial_goal)
    finally:
        agent_spawn_release("agent_loop")


def _run_agent_inner(initial_goal: str):
    log("🧠 Relay Agent Started")
    current_goal = initial_goal

    # 🛡️ Iteration guard
    guard = IterationGuard("agent_loop", max_iterations=MAX_AGENT_STEPS)

    structured_log(
        component="agent_loop",
        operation="agent_start",
        status="success",
        input_preview=initial_goal[:200],
    )

    for step in range(MAX_AGENT_STEPS):

        # 🛡️ Check iteration guard (includes timeout check)
        if not guard.can_continue():
            log(f"⚠️ Agent iteration/timeout guard triggered at step {step + 1}")
            structured_log(
                component="agent_loop",
                operation="iteration_guard",
                status="limit_reached",
                extra={"step": step + 1, "goal": current_goal[:100]},
            )
            # Return partial result instead of crashing
            log(f"⚠️ Returning partial result. Last goal: {current_goal[:200]}")
            return

        guard.tick()
        metrics_collector.record_agent_step("agent_loop")

        log(f"\n--- Agent Step {step + 1} ---")
        log(f"Current Goal: {current_goal}")

        # 1️⃣ Create Plan (safe)
        plan = safe_execute(
            create_plan, current_goal,
            component="agent_loop",
            operation="create_plan",
            max_retries=1,
            fallback_value=None,
        )

        if not plan:
            log("❌ Planner returned invalid JSON.")
            structured_log(
                component="agent_loop",
                operation="create_plan",
                status="failure",
                extra={"step": step + 1},
            )
            return

        log(f"📌 Plan: {json.dumps(plan, indent=2)}")

        # 2️⃣ Execute Tool
        result = execute_tool(plan)

        log(f"⚙ Execution Result: {result}")

        # 3️⃣ Review Result (safe)
        review = safe_execute(
            review_execution, result,
            component="agent_loop",
            operation="review_execution",
            max_retries=1,
            fallback_value=None,
        )

        log(f"🧐 Critic Review: {review}")

        if not review:
            log("❌ Critic failed.")
            structured_log(
                component="agent_loop",
                operation="review_execution",
                status="failure",
                extra={"step": step + 1},
            )
            return

        # 4️⃣ Success Check
        if "SUCCESS" in review.upper():
            log("✅ Goal Achieved.")
            structured_log(
                component="agent_loop",
                operation="agent_complete",
                status="success",
                extra={"steps": step + 1, "goal": initial_goal[:100]},
            )
            return

        # 5️⃣ Update Goal Based On Feedback
        current_goal = review

    log("⚠ Max agent steps reached without success.")
    structured_log(
        component="agent_loop",
        operation="agent_complete",
        status="partial",
        extra={"steps": MAX_AGENT_STEPS, "goal": initial_goal[:100]},
    )