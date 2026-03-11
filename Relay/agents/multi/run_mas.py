from core.multi_agent import mas
from core.logger import log
import time
import sys

def main():
    if len(sys.argv) < 2:
        goal = "Test the communication between Researcher and Developer to use the Relay API /hooks/wake endpoint."
    else:
        goal = sys.argv[1]

    log(f"🚀 Starting Multi-Agent Session for goal: {goal}")
    mas.start()

    # Initial trigger
    mas.post_message("User", f"all: Our goal is: {goal}. Orchestrator, please take the lead.")

    # Run for a bit to see communication
    try:
        for _ in range(60): # Run for 60 iterations of 10 seconds (10 mins)
            time.sleep(10)
            if not mas.is_running:
                break
    except KeyboardInterrupt:
        pass
    finally:
        mas.stop()
        log("🏁 Multi-Agent Session finished.")

if __name__ == "__main__":
    main()
