from playwright.sync_api import sync_playwright
from os.path import exists
import time

SESSION_FILE = "session.json"

def send_image_to_group(group_name, image_path):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        context = browser.new_context(
            storage_state=SESSION_FILE if exists(SESSION_FILE) else None
        )

        page = context.new_page()
        page.goto("https://web.whatsapp.com")

        page.wait_for_selector("div[role='grid']")
        context.storage_state(path=SESSION_FILE)

        # Search group
        search_box = page.locator("div[contenteditable='true']").first
        search_box.click()
        search_box.fill(group_name)

        time.sleep(2)

        page.locator(f"text={group_name}").first.click()

        # Attach image
        page.locator("span[data-icon='clip']").click()
        file_input = page.locator("input[type='file']")
        file_input.set_input_files(image_path)

        time.sleep(2)

        # Send
        page.locator("span[data-icon='send']").click()

        browser.close()


def send_text_to_group(group_name, message):
    """Send a text message to a WhatsApp group"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        context = browser.new_context(
            storage_state=SESSION_FILE if exists(SESSION_FILE) else None
        )

        page = context.new_page()
        page.goto("https://web.whatsapp.com")

        page.wait_for_selector("div[role='grid']")
        context.storage_state(path=SESSION_FILE)

        # Search group
        search_box = page.locator("div[contenteditable='true']").first
        search_box.click()
        search_box.fill(group_name)

        time.sleep(2)

        page.locator(f"text={group_name}").first.click()

        time.sleep(1)

        # Click message input box and type message
        message_box = page.locator("div[contenteditable='true'][data-tab='10']")
        message_box.click()
        message_box.fill(message)

        time.sleep(1)

        # Send
        page.locator("span[data-icon='send']").click()

        time.sleep(2)

        browser.close()