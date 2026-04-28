from core.webdriver_utils import create_driver
import os

def test_driver():
    print("Testing driver creation...")
    try:
        driver = create_driver(headless=True)
        print("Driver version:", driver.capabilities['browserVersion'])
        print("Driver initialized successfully!")
        driver.quit()
    except Exception as e:
        print(f"Driver initialization failed: {e}")

if __name__ == "__main__":
    test_driver()
