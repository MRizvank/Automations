# build_market_intel.py
import os
import sys
import time
import json

# Ensure we can import from the root
sys.path.append(os.getcwd())

from core.multi_agent import mas
from core.logger import log

def build_mission():
    mission_goal = (
        "Project: Advanced Web Intelligence Service. \n"
        "1. Research the latest trending AI automation patterns for March 2026 using web search.\n"
        "2. Extract detailed text from the top 2 technical articles found.\n"
        "3. Based on this, build a 'IntelligenceSynthesizer' in 'features/intel_synthesizer.py' that can "
        "summarize text and identify 'Key Action Items'. \n"
        "4. Write a unit test in 'tests/test_synthesizer.py' and verify it passes. \n"
        "5. Promote the finalized module to the 'services' folder."
    )
    
    print(f"\n🚀 Launching Comprehensive v3.2 Build Mission:\n")
    print("="*60)
    print(mission_goal)
    print("="*60)
    
    def console_update(text):
        # Filter for agent speech to keep console clean
        if "Agent" in text or "[" in text:
            print(f"\n{text}\n" + "-"*30)
        
    mas.set_callback(console_update)
    
    # Start the MAS Engine
    mas.start(goal=mission_goal)
    
    # We will monitor this for a significant duration as it's a "Build" task
    start_time = time.time()
    max_duration = 600 # 10 minutes for full dev cycle
    
    try:
        while mas.is_running and time.time() - start_time < max_duration:
            time.sleep(10)
            # Periodic status check
            if int(time.time() - start_time) % 60 == 0:
                print(f"... Mission in progress ({int(time.time() - start_time)}s elapsed) ...")
    except KeyboardInterrupt:
        print("\nStopping MAS...")
        mas.stop()
        return

    mas.stop()
    print("\n🏁 Mission Cycle Finished. Checking results...")

    # Final Validation of generated assets
    from tools.workspace_tools import workspace_read_file
    
    results = {
        "Synthesizer": workspace_read_file("features/intel_synthesizer.py"),
        "Tests": workspace_read_file("tests/test_synthesizer.py"),
        "Promoted": os.path.exists("services/intel_synthesizer.py")
    }
    
    print("\n📊 Mission Result Summary:")
    print(f"- Module Built: {'✅' if 'content' in results['Synthesizer'] else '❌'}")
    print(f"- Tests Written: {'✅' if 'content' in results['Tests'] else '❌'}")
    print(f"- Promoted to Core: {'✅' if results['Promoted'] else '❌ (In Staging/Features)'}")

if __name__ == "__main__":
    build_mission()
