import sys, os, time
os.chdir("smartflow")
sys.path.insert(0, ".")

from core.multi_agent import mas

def test_callback(text):
    print(f"\n[TELEGRAM SIM] {text}")

mas.set_callback(test_callback)
print("🚀 Starting MAS Test Session...")
mas.start(goal="Researcher, please find information about the campaign API. Developer, explain how to use it.")

# Let it run for 40 seconds
for i in range(4):
    print(f"--- Minute {i*10}s ---")
    time.sleep(10)

mas.stop()
print("\n🏁 Test Session Finished.")
