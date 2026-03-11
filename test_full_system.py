"""
Smartflow Full System Test Suite
Tests every component from A to Z
"""
import sys, os, time, json

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "smartflow"))
sys.path.insert(0, ".")

results = []
total_time = time.time()

def test(name, func):
    print(f"\n{'='*50}")
    print(f"TEST: {name}")
    print(f"{'='*50}")
    start = time.time()
    try:
        result = func()
        elapsed = round((time.time() - start) * 1000)
        status = "PASS" if result else "FAIL"
        print(f"  Result: {status} ({elapsed}ms)")
        results.append({"test": name, "status": status, "time_ms": elapsed, "detail": str(result)[:200]})
        return result
    except Exception as e:
        elapsed = round((time.time() - start) * 1000)
        print(f"  FAIL: {e} ({elapsed}ms)")
        results.append({"test": name, "status": "FAIL", "time_ms": elapsed, "detail": str(e)[:200]})
        return None

# ===================================================
# 1. CORE IMPORTS
# ===================================================
def test_core_imports():
    from core.logger import log
    from core.memory import save_message, load_chat_history
    from core.performance import save_daily_performance, load_daily
    from core.self_improve import apply_code_patch
    from core.model_registry import get_available_models
    print("  All core modules imported OK")
    return True
test("Core Imports", test_core_imports)

# ===================================================
# 2. SYSTEM MONITOR
# ===================================================
def test_system_monitor_import():
    from agents.system_monitor import quick_status, full_diagnostic, format_status_message, get_health_trends
    print("  System monitor imported OK")
    return True
test("System Monitor Import", test_system_monitor_import)

def test_quick_status_cold():
    from agents.system_monitor import quick_status
    s = quick_status()
    print(f"  Score: {s['score']}, Tier: {s['tier']}, CPU: {s['cpu']}%, Mem: {s['memory_percent']}%")
    print(f"  Ollama: {s['ollama']}, Models: {len(s['models'])}")
    return s["score"] >= 0 and s["tier"] in ["optimal", "moderate", "degraded", "critical"]
test("Quick Status (cold)", test_quick_status_cold)

def test_quick_status_cached():
    from agents.system_monitor import quick_status
    t = time.time()
    s = quick_status()
    elapsed_ms = round((time.time() - t) * 1000)
    print(f"  Cached call: {elapsed_ms}ms")
    return elapsed_ms < 5  # Should be <5ms from cache
test("Quick Status (cached)", test_quick_status_cached)

def test_health_score_tiers():
    from agents.system_monitor import calculate_health_score, get_performance_tier, get_adaptive_config
    # Test each tier
    for score, expected_tier in [(95, "optimal"), (70, "moderate"), (50, "degraded"), (20, "critical")]:
        tier = get_performance_tier(score)
        config = get_adaptive_config(score)
        print(f"  Score {score} -> {tier} (model: {config['preferred_model']})")
        assert tier == expected_tier, f"Expected {expected_tier}, got {tier}"
    return True
test("Health Score Tiers", test_health_score_tiers)

def test_format_status_message():
    from agents.system_monitor import format_status_message, quick_status
    msg = format_status_message(quick_status())
    print(f"  Message length: {len(msg)} chars")
    assert "System Health" in msg
    return len(msg) > 50
test("Format Status Message", test_format_status_message)

# ===================================================
# 3. ADAPTIVE LEARNING
# ===================================================
def test_adaptive_learning_import():
    from agents.adaptive_learning import (
        record_interaction, record_error, update_response_metrics,
        get_best_model, learn_pattern, get_patterns, generate_self_assessment
    )
    print("  Adaptive learning imported OK")
    return True
test("Adaptive Learning Import", test_adaptive_learning_import)

def test_record_interaction():
    from agents.adaptive_learning import record_interaction
    record_interaction("test_agent", "test query", "test response", 1.5, "test_model", True)
    print("  Interaction recorded OK")
    return True
test("Record Interaction", test_record_interaction)

def test_record_error():
    from agents.adaptive_learning import record_error, get_known_errors
    record_error("test_agent", "test_error", "test context", "test resolution")
    errors = get_known_errors("test_agent")
    print(f"  Errors for test_agent: {len(errors)}")
    return len(errors) >= 1
test("Record & Retrieve Errors", test_record_error)

def test_response_metrics():
    from agents.adaptive_learning import update_response_metrics, get_best_model
    update_response_metrics("model_a", 10.0, True)
    update_response_metrics("model_a", 12.0, True)
    update_response_metrics("model_b", 5.0, True)
    update_response_metrics("model_b", 50.0, False)
    best = get_best_model(["model_a", "model_b"])
    print(f"  Best model: {best}")
    return best == "model_a"  # Higher success rate
test("Response Metrics & Best Model", test_response_metrics)

def test_learn_pattern():
    from agents.adaptive_learning import learn_pattern, get_patterns
    learn_pattern("test_category", "test_key", "test_value")
    patterns = get_patterns("test_category")
    print(f"  Patterns in test_category: {len(patterns)}")
    return "test_key" in patterns
test("Pattern Learning", test_learn_pattern)

def test_self_assessment():
    from agents.adaptive_learning import generate_self_assessment
    assessment = generate_self_assessment()
    print(f"  Total interactions: {assessment['total_interactions']}")
    print(f"  Success rate: {assessment['overall_success_rate']}")
    print(f"  Recommendations: {len(assessment['recommendations'])}")
    return "total_interactions" in assessment
test("Self Assessment", test_self_assessment)

# ===================================================
# 4. RAG ENGINE
# ===================================================
def test_rag_import():
    from agents.rag_engine import add_document, search, build_context, get_index_stats, chunk_text
    print("  RAG engine imported OK")
    return True
test("RAG Engine Import", test_rag_import)

def test_rag_chunking():
    from agents.rag_engine import chunk_text
    text = "First paragraph about Python.\n\nSecond paragraph about JavaScript.\n\nThird paragraph about APIs."
    chunks = chunk_text(text, chunk_size=60)
    print(f"  Chunks created: {len(chunks)}")
    for i, c in enumerate(chunks):
        print(f"    [{i}] {c[:50]}...")
    return len(chunks) >= 2
test("RAG Text Chunking", test_rag_chunking)

def test_rag_embedding():
    from agents.rag_engine import get_embedding
    emb = get_embedding("Hello world, this is a test document about APIs")
    if emb:
        print(f"  Embedding dim: {len(emb)}")
        return len(emb) > 100
    else:
        print("  WARNING: Embedding model not available (nomic-embed-text)")
        return False
test("RAG Embedding", test_rag_embedding)

def test_rag_index_document():
    from agents.rag_engine import add_document, get_index_stats
    added = add_document(
        "The Smartflow campaign API endpoint is POST /v1/dialer/campaign. "
        "It requires authentication via Bearer token. "
        "Fields include campaign_name (required), agent_list (required), and skill_list (optional). "
        "The response returns a campaign_id and status.",
        source="test_doc",
        doc_type="test"
    )
    stats = get_index_stats()
    print(f"  Chunks added: {added}")
    print(f"  Total chunks in index: {stats['total_chunks']}")
    return added >= 1
test("RAG Index Document", test_rag_index_document)

def test_rag_search():
    from agents.rag_engine import search
    results = search("campaign API authentication", top_k=3)
    print(f"  Results found: {len(results)}")
    for r in results:
        print(f"    Score: {r['score']} | {r['text'][:80]}...")
    return len(results) >= 1
test("RAG Semantic Search", test_rag_search)

def test_rag_context_building():
    from agents.rag_engine import build_context
    context, refs = build_context("How to create a campaign?")
    print(f"  Context length: {len(context)} chars")
    print(f"  References: {len(refs)}")
    return len(context) > 0
test("RAG Context Building", test_rag_context_building)

def test_rag_stats():
    from agents.rag_engine import get_index_stats
    stats = get_index_stats()
    print(f"  Stats: {json.dumps(stats, indent=2)}")
    return stats["total_chunks"] >= 1
test("RAG Index Stats", test_rag_stats)

# ===================================================
# 5. REACT AGENT
# ===================================================
def test_react_import():
    from agents.react_agent import run_react, ask_react, parse_react_response
    print("  ReAct agent imported OK")
    return True
test("ReAct Agent Import", test_react_import)

def test_react_parse():
    from agents.react_agent import parse_react_response
    sample = "Thought: I need to search for information\nAction: search\nAction Input: campaign API"
    thought, action, action_input = parse_react_response(sample)
    print(f"  Thought: {thought}")
    print(f"  Action: {action}")
    print(f"  Input: {action_input}")
    return thought and action == "search" and action_input == "campaign API"
test("ReAct Parse Response", test_react_parse)

def test_react_tools_search():
    from agents.react_agent import _tool_search
    result = _tool_search("campaign API")
    print(f"  Search result: {result[:100]}...")
    return len(result) > 0
test("ReAct Tool: search()", test_react_tools_search)

def test_react_tools_list_files():
    from agents.react_agent import _tool_list_files
    result = _tool_list_files(".")
    print(f"  Files: {result[:200]}")
    return "main.py" in result or len(result) > 10
test("ReAct Tool: list_files()", test_react_tools_list_files)

def test_react_tools_read_file():
    from agents.react_agent import _tool_read_file
    result = _tool_read_file("main.py")
    print(f"  Read {len(result)} chars from main.py")
    return "import" in result
test("ReAct Tool: read_file()", test_react_tools_read_file)

def test_react_tools_calculate():
    from agents.react_agent import _tool_calculate
    result = _tool_calculate("2 + 2 * 3")
    print(f"  2 + 2 * 3 = {result}")
    return result == "8"
test("ReAct Tool: calculate()", test_react_tools_calculate)

def test_react_tools_system_status():
    from agents.react_agent import _tool_system_status
    result = _tool_system_status()
    print(f"  Status: {result[:100]}...")
    return "System Health" in result
test("ReAct Tool: system_status()", test_react_tools_system_status)

# ===================================================
# 6. LLM SERVICE (ADAPTIVE)
# ===================================================
def test_llm_service_import():
    from services.llm_service import ask_llm, call_model, is_coding_task, format_chat_history
    print("  LLM service imported OK (adaptive enabled)")
    return True
test("LLM Service Import", test_llm_service_import)

def test_llm_adaptive_check():
    from services.llm_service import ADAPTIVE_ENABLED
    print(f"  ADAPTIVE_ENABLED: {ADAPTIVE_ENABLED}")
    return ADAPTIVE_ENABLED == True
test("LLM Adaptive Enabled", test_llm_adaptive_check)

def test_coding_detection():
    from services.llm_service import is_coding_task
    coding_msg = [{"role": "user", "content": "fix this python bug in my code"}]
    normal_msg = [{"role": "user", "content": "what is the weather today"}]
    assert is_coding_task(coding_msg) == True, "Should detect coding task"
    assert is_coding_task(normal_msg) == False, "Should not detect coding task"
    print("  Coding detection: OK")
    return True
test("LLM Coding Task Detection", test_coding_detection)

def test_llm_semaphore():
    from services.llm_service import _llm_semaphore
    print(f"  Semaphore value: {_llm_semaphore._value}")
    return _llm_semaphore._value == 2
test("LLM Concurrency Semaphore", test_llm_semaphore)

# ===================================================
# 7. BOT ROUTER
# ===================================================
def test_bot_router_import():
    from core.bot_router import route_command, get_main_menu, handle_health, handle_self_report
    print("  Bot router imported OK")
    return True
test("Bot Router Import", test_bot_router_import)

def test_main_menu():
    from core.bot_router import get_main_menu
    menu = json.loads(get_main_menu())
    buttons = [btn["text"] for row in menu["keyboard"] for btn in row]
    print(f"  Menu buttons: {len(buttons)}")
    for b in buttons:
        print(f"    {b}")
    expected = ["ReAct", "RAG", "Health", "Self Report"]
    for e in expected:
        assert any(e in b for b in buttons), f"Missing button: {e}"
    return True
test("Bot Menu (All Buttons)", test_main_menu)

# ===================================================
# 8. MODEL REGISTRY
# ===================================================
def test_model_registry():
    from core.model_registry import get_available_models, supports_tool_calling
    models = get_available_models()
    print(f"  Available models: {len(models)}")
    for m in models[:5]:
        print(f"    {m['name']} (tool_calling: {m['tool_calling']})")
    return len(models) >= 1
test("Model Registry", test_model_registry)

# ===================================================
# 9. MEMORY SYSTEM
# ===================================================
def test_memory():
    from core.memory import save_message, load_chat_history
    save_message("test_chat", "user", "test message")
    save_message("test_chat", "assistant", "test response")
    history = load_chat_history("test_chat", limit=5)
    print(f"  Messages in history: {len(history)}")
    return len(history) >= 2
test("Chat Memory", test_memory)

# ===================================================
# 10. PERFORMANCE SYSTEM
# ===================================================
def test_performance():
    from core.performance import save_daily_performance, load_daily
    save_daily_performance({"date": "2026-02-27", "test": True})
    data = load_daily()
    print(f"  Performance entries: {len(data)}")
    return len(data) >= 1
test("Performance System", test_performance)

# ===================================================
# 11. LIVE LLM TEST (if Ollama is running)
# ===================================================
def test_llm_live():
    from services.llm_service import ask_llm
    history = [{"role": "user", "content": "Reply with only: OK"}]
    t = time.time()
    response = ask_llm(history)
    elapsed = round(time.time() - t, 2)
    print(f"  Response ({elapsed}s): {response[:100]}")
    return len(response) > 0 and elapsed < 60
test("Live LLM Response", test_llm_live)


# ===================================================
# FINAL REPORT
# ===================================================
total_elapsed = round(time.time() - total_time, 2)
passed = sum(1 for r in results if r["status"] == "PASS")
failed = sum(1 for r in results if r["status"] == "FAIL")

print("\n" + "="*60)
print(f"  FINAL RESULTS: {passed}/{len(results)} PASSED | {failed} FAILED | {total_elapsed}s total")
print("="*60)

for r in results:
    icon = "✅" if r["status"] == "PASS" else "❌"
    print(f"  {icon} {r['test']} ({r['time_ms']}ms)")

# Save results to file
report_path = os.path.join("..", "smartflow_test_results.json")
with open(report_path, "w") as f:
    json.dump({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "passed": passed, "failed": failed, "total_time_s": total_elapsed, "results": results}, f, indent=2)
print(f"\nResults saved to: {report_path}")
