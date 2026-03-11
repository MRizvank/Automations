# v32_power_demo.py
import os
import sys
import json
import time

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.workspace_tools import workspace_list_main, workspace_read_file, workspace_create_file
from tools.web_tools import web_search
from services.llm_service import ask_llm
from core.reliability import safe_execute
from core.logger import log

def generate_v32_power_report():
    print("🚀 --- Relay v4.0 Power Demonstration --- 🚀")
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "version": "3.2.2",
        "intelligence": {},
        "reliability": {},
        "web_status": "Checking...",
        "architecture": {}
    }

    # 1. 🌐 Test Web Intelligence (Reliability Check)
    log("🌐 Step 1: Checking Web Intelligence Link...")
    search_test = safe_execute(web_search, "Python 2026", max_results=1)
    report["web_status"] = "ONLINE" if "http" in str(search_test).lower() else "LIMITED (Offline/RAG only)"
    
    # 2. 🏗️ Architecture Discovery (Workspace Tools)
    log("🏗️ Step 2: Mapping Core Architecture...")
    core_files = workspace_list_main("core")
    services_files = workspace_list_main("services")
    report["architecture"]["core_module_count"] = len(core_files.get("files", []))
    report["architecture"]["services_count"] = len(services_files.get("files", []))
    
    # 3. 🛡️ Reliability Audit (Reading System State)
    log("🛡️ Step 3: Auditing Reliability Governor...")
    rel_path = "c:/Users/Finsera/Desktop/git/Automations/Smartflow/data/reliability/observability_trends.jsonl"
    if os.path.exists(rel_path):
        with open(rel_path, 'r') as f:
            lines = f.readlines()
            report["reliability"]["health_snapshots"] = len(lines)
    else:
        report["reliability"]["health_snapshots"] = 0

    # 4. 🧠 Agent Persona Verification (LLM-Based Analysis)
    log("🧠 Step 4: Verifying Agent Personas via Reasoning...")
    persona_content = workspace_read_file("agents/profiles/orchestrator.md")
    if "content" in persona_content:
        prompt = f"Does the following persona belong to v3.2? Return ONLY 'YES' or 'NO'.\n\n{persona_content['content'][:500]}"
        verification = ask_llm(prompt, model_hint="critic").strip()
        report["intelligence"]["persona_v32_verified"] = "YES" in verification
    
    # 5. ✍️ Atomic Report Generation
    log("✍️ Step 5: Generating Atomic Final Report...")
    output_path = "reports/v32_system_master_report.json"
    workspace_create_file(output_path, json.dumps(report, indent=2), overwrite=True)
    
    print(f"\n✅ --- MISSION COMPLETE --- ✅")
    print(f"Report Generated: {output_path}")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    generate_v32_power_report()
