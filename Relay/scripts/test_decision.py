from core.multi_agent import mas
from core.logger import log
import time

def run_turn_based_test():
    log("🚀 Starting Turn-Based Decision Test...")
    mas.start()
    
    # 1. Orchestrator Plan
    log("📢 [User]: Orchestrator, plan the task.")
    mas.post_message("User", "Orchestrator: Automate Lead List toggle. Plan the steps.")
    time.sleep(120) # Slower for local LLM
    
    # 2. Researcher Context
    log("📢 [User]: Researcher, find the endpoints based on the plan.")
    mas.post_message("User", "Researcher: Find API details for the Lead List toggle.")
    time.sleep(120)
    
    # 3. Developer Code
    log("📢 [User]: Developer, write the code using Researcher's findings.")
    mas.post_message("User", "Developer: Write the code.")
    time.sleep(120)
    
    # 4. Critic Decision
    log("📢 [User]: Critic, finalize and verify.")
    mas.post_message("User", "Critic: Review and finalize the decision.")
    time.sleep(120)
    
    mas.stop()
    log("🏁 Decision Test Finished.")

if __name__ == "__main__":
    run_turn_based_test()
