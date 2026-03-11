import os
import sys
import time
import threading

# Ensure current directory is in path
sys.path.append(os.getcwd())

from core.bot_router import route_command
from core.logger import log

def test_telegram_mas_integration():
    log("🧪 Testing Telegram -> Multi-Agent Integration...")
    
    # Mock chat_id
    TEST_CHAT_ID = 123456789
    
    # Simulate the /mas command as if it came from Telegram
    test_goal = "/mas Generate a python snippet to fetch all campaign names using the Relay API."
    
    log(f"📥 Simulating Telegram message: {test_goal}")
    
    # This should trigger the MAS in a background thread
    handled = route_command(test_goal, TEST_CHAT_ID)
    
    if handled:
        log("✅ Command accepted by router. Waiting for agents to finish (approx 3 mins)...")
        # We wait to see if threads are running and logs are generated
        time.sleep(180) # Adjust based on local speed
    else:
        log("❌ Command failed to route.")

if __name__ == "__main__":
    test_telegram_mas_integration()
