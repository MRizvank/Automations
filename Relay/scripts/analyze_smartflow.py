# analyze_relay.py
import os
import sys
import json
import re

# Ensure we can import from the root
sys.path.append(os.getcwd())

from core.multi_agent import mas

def run_analysis_mission():
    mission_goal = (
        "Perform a deep structural analysis of the Relay core. \n"
        "1. Identify every file in 'core/' and 'services/'. \n"
        "2. Parse their imports to find the 'Most Depended-On' module. \n"
        "3. Create a summary in 'reports/architecture_insights.md'. \n"
        "4. Also create a raw data file 'reports/module_dependency_map.json'. \n"
        "5. The Critic must audit the MD file for technical accuracy before completion."
    )
    
    print(f"\n🚀 Launching RELAY CORE ANALYSIS mission...")
    print("="*60)
    
    def console_update(text):
        if "[" in text: 
            print(f"\n{text}")
            
    mas.set_callback(console_update)
    mas.start(goal=mission_goal)
    
    # Monitor progress
    max_wait = 240
    start = time.time()
    while mas.is_running and (time.time() - start < max_wait):
        time.sleep(5)
    
    mas.stop()
    print("\n🏁 Mission Concluded. Verifying artifacts...")
    
    # Check artifacts
    md_path = "reports/architecture_insights.md"
    json_path = "reports/module_dependency_map.json"
    
    if os.path.exists(md_path):
        print(f"✅ Created: {md_path}")
    if os.path.exists(json_path):
        print(f"✅ Created: {json_path}")

if __name__ == "__main__":
    import time
    run_analysis_mission()
