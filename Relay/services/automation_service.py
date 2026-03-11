import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

def create_driver(headless=True, download_dir=None):
    """Utility to create a selenium driver with standard settings."""
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument("--headless=new")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--start-maximized")

    if download_dir:
        prefs = {"download.default_directory": download_dir}
        chrome_options.add_experimental_option("prefs", prefs)

    # In a real system, you'd specify the chromedriver path
    # Assuming it exists in Relay/drivers/chromedriver-win64/chromedriver.exe
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    chromedriver_path = os.path.join(base_dir, "drivers", "chromedriver-win64", "chromedriver.exe")
    
    return webdriver.Chrome(service=Service(chromedriver_path), options=chrome_options)
