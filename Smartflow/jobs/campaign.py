import os
import traceback
from datetime import datetime
from config.settings import CLOUDPHONE_USERNAME as USERNAME, CLOUDPHONE_PASSWORD as PASSWORD
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from core.bot_bridge import get_user_input
from services.telegram import send_telegram_message
import json

# =====================================
# CONFIG
# =====================================

HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

BASE_URL = "https://cloudphone.tatateleservices.com"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMEDRIVER_PATH = os.path.join(BASE_DIR, "drivers", "chromedriver-win64", "chromedriver.exe")

PRIMARY_BUTTON_KEYWORDS = ["next", "finish", "submit", "save", "update"]

# =====================================
# LOGGER
# =====================================

def log(msg, chat_id=None):
    from core.utils import log as core_log
    core_log(msg)
    if chat_id:
        send_telegram_message(msg, chat_id=chat_id)

# =====================================
# DRIVER
# =====================================

def create_driver():
    chrome_options = Options()

    if HEADLESS:
        chrome_options.add_argument("--headless=new")

    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    return webdriver.Chrome(
        service=Service(CHROMEDRIVER_PATH),
        options=chrome_options
    )

# =====================================
# LOGIN
# =====================================

def login(driver, wait):
    log("Opening login page...")
    driver.get(f"{BASE_URL}/login")

    wait.until(EC.presence_of_element_located((By.ID, "login_id"))).send_keys(USERNAME)
    driver.find_element(By.ID, "password").send_keys(PASSWORD)
    driver.find_element(By.ID, "login_button").click()

    wait.until(EC.url_contains("welcome"))
    log("Login successful ✅", chat_id=wait._chat_id if hasattr(wait, '_chat_id') else None)

# =====================================
# CAMPAIGN SELECT
# =====================================

def select_campaign(chat_id):
    campaigns = [
        ("RECENT INCORPORATION", "358490"),
        ("META LEADS", "350264"),
        ("RAW LEADS", "349248"),
    ]

    keyboard = {
        "keyboard": [[{"text": name}] for name, cid in campaigns],
        "resize_keyboard": True,
        "one_time_keyboard": True
    }
    
    prompt = "🎯 *Select Campaign:*"
    choice_text = get_user_input(chat_id, prompt, reply_markup=json.dumps(keyboard))
    
    if not choice_text: return None
    
    for name, cid in campaigns:
        if name in choice_text:
            return cid
    return None

# =====================================
# OPEN EDIT PAGE
# =====================================

def open_edit_page(driver, wait, campaign_id):
    url = f"{BASE_URL}/edit-dialer-campaign/{campaign_id}"
    log(f"Opening: {url}")
    driver.get(url)
    wait.until(EC.url_contains("/edit-dialer-campaign/"))
    log("Edit page loaded ✅", chat_id=wait._chat_id if hasattr(wait, '_chat_id') else None)

# =====================================
# JS MULTI-SELECT USING fs-DOM
# =====================================

def select_all_dial_status_js(driver, wait):

    log("Selecting dial statuses using DOM-based JS...")

    js_code = """
    return (function () {
        const wraps = document.querySelectorAll(".fs-wrap");
        let targetWrap = null;

        for (const wrap of wraps) {
            const groupLabel = wrap.querySelector(".fs-optgroup-label");
            if (groupLabel && groupLabel.innerText.includes("Dial Status")) {
                targetWrap = wrap;
                break;
            }
        }

        if (!targetWrap) return "DIAL_STATUS_GROUP_NOT_FOUND";

        const trigger = targetWrap.querySelector(".fs-label-wrap");
        if (!trigger) return "TRIGGER_NOT_FOUND";

        if (!targetWrap.classList.contains("fs-open")) trigger.click();

        const options = targetWrap.querySelectorAll(".fs-option");
        let clickedCount = 0;

        // Step 1: Handle "All" option if it exists and is selected
        options.forEach(opt => {
            const label = opt.querySelector(".fs-option-label");
            if (label && label.innerText.trim() === "All" && opt.classList.contains("selected")) {
                opt.click();
            }
        });

        // Step 2: Set desired statuses
        const before11 = new Date().getHours() < 11;
        const excludedAfter11 = ["Intrested (INT)", "Invalid Num (INNUM)", "Not Intrested (NOI)", "Prospect (PRO)", "Unallocated Number (UNNUM)"];
        const allStatuses = ["Answered (ANS)", "Busy (BSY)", "CALL BACK TO CUSTOMER (CBC)", "CALL DISCONNECTED (CLD)", "Call Rejected (CREJT)", "Channel Issue (CHISS)", "Intrested (INT)", "Invalid Num (INNUM)", "Network Issue (NETWK)", "New", "NOT CONNECTED (NOC)", "Not Intrested (NOI)", "Prospect (PRO)", "Receiver is Busy (NOANS)", "Receiver is busy (RCBUS)", "SWITCH OFF (SWO)", "System Failure (SYFAL)", "Unallocated Number (UNNUM)", "Undisposed"];
        const allowed = before11 ? ["New"] : allStatuses.filter(s => !excludedAfter11.includes(s));

        options.forEach(opt => {
            const label = opt.querySelector(".fs-option-label");
            if (!label || label.innerText.trim() === "All") return;
            const text = label.innerText.trim();
            const isSelected = opt.classList.contains("selected");

            if (allowed.includes(text)) {
                if (!isSelected) { opt.click(); clickedCount++; }
            } else {
                if (isSelected) { opt.click(); }
            }
        });

        trigger.click(); // Close
        const finalLabel = targetWrap.querySelector(".fs-label").innerText;
        return "SUCCESS:" + clickedCount + "|LABEL:" + finalLabel;
    })();
    """

    result = driver.execute_script(js_code)
    log(f"Dialer selection: {result}", chat_id=wait._chat_id)

def select_new_status_only_js(driver, wait):
    """Specifically enable 'New' status only."""
    log("Selecting 'New' status only using DOM-based JS...")
    js_code = """
    return (function () {
        const wraps = document.querySelectorAll(".fs-wrap");
        let targetWrap = null;

        for (const wrap of wraps) {
            const groupLabel = wrap.querySelector(".fs-optgroup-label");
            if (groupLabel && groupLabel.innerText.includes("Dial Status")) {
                targetWrap = wrap;
                break;
            }
        }

        if (!targetWrap) return "DIAL_STATUS_GROUP_NOT_FOUND";

        const trigger = targetWrap.querySelector(".fs-label-wrap");
        if (!trigger) return "TRIGGER_NOT_FOUND";

        if (!targetWrap.classList.contains("fs-open")) trigger.click();

        const options = targetWrap.querySelectorAll(".fs-option");
        let count = 0;

        // Step 1: Unselect "All" if selected
        options.forEach(opt => {
            const label = opt.querySelector(".fs-option-label");
            if (label && label.innerText.trim() === "All" && opt.classList.contains("selected")) {
                opt.click();
            }
        });

        // Step 2: Select only "New"
        options.forEach(opt => {
            const label = opt.querySelector(".fs-option-label");
            if (!label || label.innerText.trim() === "All") return;
            const text = label.innerText.trim();
            const isSelected = opt.classList.contains("selected");

            if (text === "New") {
                if (!isSelected) { opt.click(); count++; }
            } else {
                if (isSelected) { opt.click(); }
            }
        });
        
        trigger.click(); // Close
        const finalLabel = targetWrap.querySelector(".fs-label").innerText;
        return "SUCCESS:" + count + "|LABEL:" + finalLabel;
    })();
    """
    result = driver.execute_script(js_code)
    log(f"Status selection result: {result}", chat_id=wait._chat_id)

# =====================================
# EDIT VISIBLE ELEMENTS
# =====================================

def edit_visible_elements(driver, wait):

    while True:

        elements = driver.find_elements(
            By.XPATH,
            "//input[not(@type='hidden')] | //textarea | //select | //button"
        )

        visible = [e for e in elements if e.is_displayed()]

        if not visible:
            log("No visible elements found.", chat_id=wait._chat_id)
            return

        keyboard = {"keyboard": [], "resize_keyboard": True}
        row = []
        for i, el in enumerate(visible):
            label = el.get_attribute("name") or el.text or el.tag_name
            row.append({"text": f"{i}. {label}"})
            if len(row) == 2:
                keyboard["keyboard"].append(row)
                row = []
        if row: keyboard["keyboard"].append(row)
        keyboard["keyboard"].append([{"text": "❌ Exit to Campaign Menu"}])

        choice = get_user_input(wait._chat_id, "📝 *Select element to edit:*", reply_markup=json.dumps(keyboard))

        if not choice or "Exit" in choice:
            log("Exited Edit Fields.", chat_id=wait._chat_id)
            return

        choice_idx = choice.split(".")[0].strip()
        if not choice_idx.isdigit():
            send_telegram_message("⚠️ Invalid selection.", chat_id=wait._chat_id)
            continue

        choice_idx = int(choice_idx)

        if choice_idx < 0 or choice_idx >= len(visible):
            send_telegram_message("⚠️ Invalid index.", chat_id=wait._chat_id)
            continue

        element = visible[choice_idx]
        tag = element.tag_name.lower()

        if tag in ["input", "textarea"]:
            value = get_user_input(wait._chat_id, f"⌨️ Enter value for *{tag}* (or 'x' to cancel):")
            if not value or value.lower() == "x":
                continue

            driver.execute_script("""
                arguments[0].scrollIntoView({block:'center'});
                arguments[0].value='';
                arguments[0].value=arguments[1];
                arguments[0].dispatchEvent(new Event('input',{bubbles:true}));
                arguments[0].dispatchEvent(new Event('change',{bubbles:true}));
            """, element, value)

            log("Value updated ✅", chat_id=wait._chat_id)

        elif tag == "select":
            select = Select(element)
            keyboard = {"keyboard": [], "resize_keyboard": True}
            for i, opt in enumerate(select.options):
                keyboard["keyboard"].append([{"text": f"{i}. {opt.text}"}])
            keyboard["keyboard"].append([{"text": "❌ Cancel"}])

            opt_choice = get_user_input(wait._chat_id, "🔘 *Select option:*", reply_markup=json.dumps(keyboard))

            if not opt_choice or "Cancel" in opt_choice:
                continue

            idx = opt_choice.split(".")[0].strip()
            if idx.isdigit():
                select.select_by_index(int(idx))
                log("Option selected ✅", chat_id=wait._chat_id)
            else:
                send_telegram_message("⚠️ Invalid option.", chat_id=wait._chat_id)

        elif tag == "button":
            driver.execute_script("arguments[0].click();", element)
            log("Button clicked ✅")
# =====================================
# LEAD LIST HANDLER
# =====================================

def handle_lead_list(driver, wait):
    # Open modal
    try:
        btn = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(.,'Lead') or contains(.,'Select')]")
            )
        )
        driver.execute_script("arguments[0].click();", btn)
        log("Lead List modal opened ✅")
    except Exception as e:
        log(f"Lead List button not found: {str(e)}", chat_id=wait._chat_id)
        return
    
    # Wait for modal content
    try:
        wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class,'modal-content')]")))
    except:
        log("Lead List modal content didn't load in time.", chat_id=wait._chat_id)
        return

    keyboard = {
        "keyboard": [
            [{"text": "✅ View Active"}, {"text": "💤 View Inactive"}],
            [{"text": "🔄 Toggle Status"}, {"text": "🗑️ Delete List"}],
            [{"text": "➕ Add Lead List"}, {"text": "💾 Update & Exit"}]
        ],
        "resize_keyboard": True
    }

    while True:
        choice = get_user_input(wait._chat_id, "📁 *LEAD LIST MENU:*", reply_markup=json.dumps(keyboard))
        if not choice: return

        if "Active" in choice:
            try:
                active_tab = driver.find_element(By.XPATH, "//div[contains(@class,'modal')]//li[contains(.,'ACTIVE')] | //div[contains(@class,'modal')]//button[contains(.,'ACTIVE')]")
                driver.execute_script("arguments[0].click();", active_tab)
                log("Switched to ACTIVE tab ✅", chat_id=wait._chat_id)
            except:
                log("⚠️ ACTIVE tab not found.", chat_id=wait._chat_id)

        elif "Inactive" in choice:
            try:
                inactive_tab = driver.find_element(By.XPATH, "//div[contains(@class,'modal')]//li[contains(.,'INACTIVE')] | //div[contains(@class,'modal')]//button[contains(.,'INACTIVE')]")
                driver.execute_script("arguments[0].click();", inactive_tab)
                log("Switched to INACTIVE tab ✅", chat_id=wait._chat_id)
            except:
                log("⚠️ INACTIVE tab not found.", chat_id=wait._chat_id)

        elif "Toggle Status" in choice:
            # Look for rows in the modal body
            rows = driver.find_elements(By.XPATH, "//div[contains(@class,'modal-body')]//tr | //div[contains(@class,'modal-body')]//div[contains(@class,'row') and not(contains(@class,'modal'))]")
            visible_rows = [r for r in rows if r.is_displayed()]
            
            if not visible_rows:
                send_telegram_message("⚠️ No lists found in current tab.", chat_id=wait._chat_id)
                continue

            list_keyboard = {"keyboard": [], "resize_keyboard": True}
            row_data = []
            for i, row_el in enumerate(visible_rows):
                text = row_el.text.strip().replace("\n", " ")
                if not text: continue
                name = text.split("  ")[0][:30] # Grab roughly the first part
                list_keyboard["keyboard"].append([{"text": f"{i}. {name}"}])
                row_data.append(row_el)
            
            list_keyboard["keyboard"].append([{"text": "❌ Cancel"}])

            idx_choice = get_user_input(wait._chat_id, "🔄 *Select list to toggle:*", reply_markup=json.dumps(list_keyboard))
            if not idx_choice or "Cancel" in idx_choice: continue

            try:
                idx = int(idx_choice.split(".")[0].strip())
                target_row = row_data[idx]
                # Toggle checkbox or switch
                toggle = target_row.find_element(By.XPATH, ".//input[@type='checkbox'] | .//span[contains(@class,'switch')] | .//div[contains(@class,'checkbox')]")
                driver.execute_script("arguments[0].click();", toggle)
                log(f"Status toggled for list {idx} ✅", chat_id=wait._chat_id)
            except Exception as e:
                log(f"⚠️ Toggle failed: {str(e)}", chat_id=wait._chat_id)

        elif "Delete" in choice:
            # Target buttons with trash icon or btn-danger
            btns = driver.find_elements(By.XPATH, "//div[contains(@class,'modal-body')]//button[contains(@class,'btn-danger') or .//i[contains(@class,'trash')]]")
            if not btns:
                send_telegram_message("⚠️ No delete buttons found.", chat_id=wait._chat_id)
                continue

            del_keyboard = {"keyboard": [], "resize_keyboard": True}
            for i, _ in enumerate(btns):
                del_keyboard["keyboard"].append([{"text": f"🗑️ Delete List {i}"}])
            del_keyboard["keyboard"].append([{"text": "❌ Cancel"}])

            del_choice = get_user_input(wait._chat_id, "🗑️ *Select list to delete:*", reply_markup=json.dumps(del_keyboard))
            if not del_choice or "Cancel" in del_choice: continue

            try:
                idx = int(del_choice.replace("🗑️ Delete List ", "").strip())
                driver.execute_script("arguments[0].click();", btns[idx])
                log(f"Delete clicked for list {idx} ✅", chat_id=wait._chat_id)
                # Handle potential confirmation alert
                try:
                    alert = driver.switch_to.alert
                    alert.accept()
                    log("Confirmation alert accepted ✅", chat_id=wait._chat_id)
                except:
                    pass
            except Exception as e:
                log(f"⚠️ Delete failed: {str(e)}", chat_id=wait._chat_id)

        elif "Add" in choice:
            try:
                add_btn = driver.find_element(By.XPATH, "//button[contains(.,'Add Lead List')]")
                driver.execute_script("arguments[0].click();", add_btn)
                log("Add Lead List clicked ✅", chat_id=wait._chat_id)
            except:
                log("⚠️ Add Lead List button not found.", chat_id=wait._chat_id)

        elif "Update & Exit" in choice or "Exit" in choice:
            try:
                exit_btn = driver.find_element(By.XPATH, "//button[contains(.,'Update & Exit')] | //button[contains(.,'Exit')] | //button[contains(text(),'×')]")
                driver.execute_script("arguments[0].click();", exit_btn)
                log("Exited Lead List modal ✅", chat_id=wait._chat_id)
            except:
                log("⚠️ Exit button not found.", chat_id=wait._chat_id)
            return
# =====================================
# PRIMARY BUTTON CLICK
# =====================================

def click_primary_action(driver, wait):

    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

    buttons = driver.find_elements(
        By.XPATH,
        "//*[self::button or self::input[@type='submit'] or self::a]"
    )

    for btn in buttons:

        if not btn.is_displayed() or not btn.is_enabled():
            continue

        text = (
            btn.text
            or btn.get_attribute("value")
            or btn.get_attribute("innerText")
            or ""
        ).strip().lower()

        for keyword in PRIMARY_BUTTON_KEYWORDS:
            if keyword in text:
                driver.execute_script("arguments[0].click();", btn)
                log(f"{keyword.upper()} clicked ✅", chat_id=wait._chat_id if hasattr(wait, '_chat_id') else None)

                if "finish" in text:
                    return "FINISHED"

                return "NEXT"

    return None

# =====================================
# WIZARD
# =====================================

def wizard(driver, wait):
    chat_id = wait._chat_id
    keyboard = {
        "keyboard": [
            [{"text": "📝 Edit Fields"}, {"text": "🪄 Auto Dial Status"}],
            [{"text": "🆕 New Only"}, {"text": "📁 Lead List"}],
            [{"text": "➡️ Next Step"}, {"text": "🛑 Exit Automation"}]
        ],
        "resize_keyboard": True
    }

    while True:
        choice = get_user_input(chat_id, "🧙‍♂️ *CAMPAIGN WIZARD:*", reply_markup=json.dumps(keyboard))
        if not choice: return

        if "Edit Fields" in choice:
            edit_visible_elements(driver, wait)

        elif "Auto Dial Status" in choice:
            select_all_dial_status_js(driver, wait)

        elif "New Only" in choice:
            select_new_status_only_js(driver, wait)

        elif "Lead List" in choice:
            handle_lead_list(driver, wait)

        elif "Next Step" in choice:
            result = click_primary_action(driver, wait)
            if result == "FINISHED":
                log("Campaign flow completed successfully ✅", chat_id=chat_id)
                return

        elif "Exit Automation" in choice:
            log("User exited automation.", chat_id=chat_id)
            return
        else:
            send_telegram_message("⚠️ Invalid option.", chat_id=chat_id)

# =====================================
# MAIN
# =====================================

def run_campaign_automation(chat_id=None):

    driver = create_driver()
    wait = WebDriverWait(driver, 30)
    wait._chat_id = chat_id

    try:
        login(driver, wait)

        cid = select_campaign(chat_id)
        if not cid:
            log("No campaign selected. Exiting.", chat_id=chat_id)
            return

        open_edit_page(driver, wait, cid)
        wizard(driver, wait)

    except Exception as e:
        log(f"ERROR: {repr(e)}", chat_id=chat_id)
        traceback.print_exc()

    finally:
        driver.quit()
        log("Browser closed.", chat_id=chat_id)

if __name__ == "__main__":
    run_campaign_automation()