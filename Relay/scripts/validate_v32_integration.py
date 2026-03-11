# validate_v32_integration.py
import os
import sys
import time
import json

# Ensure we can import from the root
sys.path.append(os.getcwd())

from core.multi_agent import mas
from core.logger import log

def run_integration_mission():
    mission_goal = (
        "Research the latest public IP of this machine using web search, "
        "then create a file 'features/network_info.py' in the workspace that stores this IP "
        "and provides a function to get it. Write a test to verify the file was created correctly."
    )
    
    print(f"\n🚀 Starting MAS Validation Mission: {mission_goal}\n")
    
    # Custom callback to see agent progress in console
    def console_update(text):
        print(f"\n{text}\n" + "-"*50)
        
    mas.set_callback(console_update)
    
    # Start MAS
    mas.start(goal=mission_goal)
    
    # Wait for completion (timeout 120s for this validation)
    start_time = time.time()
    while mas.is_running and time.time() - start_time < 300:
        time.sleep(5)
        
    if mas.is_running:
        print("⚠️ Mission timed out, but let's check the workspace status.")
        mas.stop()
    else:
        print("🏁 Mission reported completion.")

    # Validate workspace output
    from tools.workspace_tools import workspace_build_report, workspace_read_file
    report = workspace_build_report()
    
    print("\n📦 Workspace Validation Report:")
    print(f"- Features: {report.get('features', 0)}")
    print(f"- Staged: {report.get('staged', 0)}")
    
    # Check if the specific file exists
    check_file = "features/network_info.py"
    res = workspace_read_file(check_file)
    if "content" in res:
        print(f"✅ FOUND: {check_file}")
        print(f"📄 Content Preview:\n{res['content'][:100]}...")
    else:
        print(f"❌ NOT FOUND: {check_file}")

if __name__ == "__main__":
    try:
        run_integration_mission()
    except KeyboardInterrupt:
        mas.stop()
        print("\nStopped.")
    except Exception as e:
        print(f"\nError: {e}")
        mas.stop()
