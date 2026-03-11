import os
import traceback
import json
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Import centralized settings and utilities
from config.settings import CLOUDPHONE_USERNAME, CLOUDPHONE_PASSWORD
from core.logger import log
from services.telegram_service import send_telegram_message
from services.automation_service import create_driver

# =====================================
# CONFIG
# =====================================

BASE_URL = "https://cloudphone.tatateleservices.com"

# =====================================
# LOGGER HELPER
# =====================================

def log_msg(msg, chat_id=None):
    log(msg)
    if chat_id:
        send_telegram_message(msg, chat_id=chat_id)

# =====================================
# LOGIN
# =====================================

def login(driver, wait, chat_id=None):
    """
    Standard login function for Tata Cloudphone.
    """
    try:
        log_msg("Opening login page...", chat_id=chat_id)
        driver.get(f"{BASE_URL}/login")
        
        # Wait for page load
        wait.until(lambda d: d.execute_script("return document.readyState") == "complete")

        # Fill credentials
        wait.until(EC.presence_of_element_located((By.ID, "login_id"))).send_keys(CLOUDPHONE_USERNAME)
        driver.find_element(By.ID, "password").send_keys(CLOUDPHONE_PASSWORD)
        driver.find_element(By.ID, "login_button").click()

        # Wait for successful login redirect
        wait.until(EC.url_contains("welcome"))
        log_msg("Login successful ✅", chat_id=chat_id)
        return True
    except Exception as e:
        log_msg(f"❌ Login failed: {str(e)}", chat_id=chat_id)
        return False

# =====================================
# MAIN LEADS AUTOMATION
# =====================================

def run_leads_automation(chat_id=None):
    """
    Placeholder for leads automation logic.
    """
    log_msg("🚀 Starting Leads Automation...", chat_id=chat_id)
    
    # Create driver using centralized service
    # Set headless=False if you want to see the browser during development
    driver = create_driver(headless=True)
    wait = WebDriverWait(driver, 30)

    try:
        if login(driver, wait, chat_id=chat_id):
            # Add specific lead management logic here
            log_msg("Ready for lead management tasks.", chat_id=chat_id)
            pass
            
    except Exception as e:
        log_msg(f"ERROR in Leads Automation: {repr(e)}", chat_id=chat_id)
        traceback.print_exc()

    finally:
        driver.quit()
        log_msg("Browser closed.", chat_id=chat_id)

if __name__ == "__main__":
    run_leads_automation()
