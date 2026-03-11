from core.webdriver_utils import create_driver
import os
import sys

# Ensure we can import from the root
sys.path.append(os.getcwd())

CD_PATH = os.path.join(os.getcwd(), "drivers", "chromedriver-win64", "chromedriver.exe")

try:
    print(f"Creating driver with {CD_PATH}...")
    driver = create_driver(CD_PATH, headless=True)
    print("Driver created! Opening Google...")
    driver.get("https://www.google.com/search?q=Python")
    print(f"Current Title: {driver.title}")
    
    # Check if we see results
    from selenium.webdriver.common.by import By
    results = driver.find_elements(By.CSS_SELECTOR, "h3")
    print(f"Found {len(results)} search results!")
    for i, r in enumerate(results[:3], 1):
        print(f"{i}. {r.text}")
    
    driver.quit()
    print("Test passed!")

except Exception as e:
    print(f"FAILED: {e}")
