import os
import sys
import json
from datetime import datetime

# Add root to sys.path
sys.path.append(os.getcwd())

try:
    from agents.system_monitor import get_system_snapshot, quick_status, full_diagnostic, format_status_message
    from agents.adaptive_learning import get_known_errors
    from core.reliability import STRUCTURED_LOG_FILE
    
    print("--- RELAY v4.0 SYSTEM STATUS REPORT ---")
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 40)
    
    # 1. System Snapshot
    snapshot = get_system_snapshot(full=True)
    print(f"CPU Usage: {snapshot['cpu_percent']}%")
    print(f"Memory: {snapshot['memory']['percent']}% ({snapshot['memory']['used_gb']}GB Used / {snapshot['memory']['available_gb']}GB Available)")
    print(f"Ollama Status: {snapshot['ollama_status'].upper()}")
    if snapshot['ollama_models_loaded']:
        print(f"Loaded Models: {', '.join(snapshot['ollama_models_loaded'])}")
    print(f"Network: {'ONLINE' if snapshot['network_ok'] else 'OFFLINE'}")
    
    # 2. Reliability Health
    status_msg = quick_status()
    print(f"\nReliability Tier: {status_msg}")
    
    # 3. Known Errors
    errors = get_known_errors()
    if errors:
        print("\nRecent Detected Errors:")
        for err, count in list(errors.items())[:5]:
            print(f"  - {err}: {count} occurrences")
    else:
        print("\nRecent Errors: NONE detected")

    # 4. Process Check
    print(f"\nActive Python Processes: {snapshot['python_processes']}")

except Exception as e:
    print(f"Error gathering status: {e}")
