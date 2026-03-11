import os
import time
import zipfile
import glob
import requests
import pandas as pd
from datetime import datetime
from openpyxl import load_workbook, Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

# Import centralized settings and utilities
from config.settings import CLOUDPHONE_USERNAME, CLOUDPHONE_PASSWORD, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from core.logger import log
from services.telegram_service import send_telegram_message, send_telegram_file
from jobs.talktime_calculation import process_talktime_report
from core.webdriver_utils import create_driver # NEW

# =====================================
# CONFIG
# =====================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_FOLDER = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_FOLDER, exist_ok=True)
CHROMEDRIVER_PATH = os.path.join(BASE_DIR, "drivers", "chromedriver-win64", "chromedriver.exe")

generated_files = []

# =====================================
# WAIT FOR DOWNLOAD
# =====================================

def wait_for_download(timeout=180):
    log("Waiting for download...")
    start = time.time()
    while True:
        if any(f.endswith(".crdownload") for f in os.listdir(REPORTS_FOLDER)):
            time.sleep(2)
        else:
            zips = [f for f in glob.glob(os.path.join(REPORTS_FOLDER, "*.zip"))
                    if "chromedriver" not in f.lower()]
            if zips:
                log("Download complete.")
                generated_files.append(zips[0])
                return zips[0]
        if time.time() - start > timeout:
            raise Exception("Download timeout")

# =====================================
# LOGIN
# =====================================

def login(driver, wait):
    log("Opening login page...")
    driver.get("https://cloudphone.tatateleservices.com/login")
    wait.until(lambda d: d.execute_script("return document.readyState") == "complete")

    driver.find_element(By.ID, "login_id").send_keys(CLOUDPHONE_USERNAME)
    driver.find_element(By.ID, "password").send_keys(CLOUDPHONE_PASSWORD)
    driver.find_element(By.ID, "login_button").click()

    wait.until(EC.url_contains("welcome"))
    log("Login successful")

# =====================================
# FETCH REPORT
# =====================================

def fetch_refresh_export(driver, wait, chat_id=None):
    log("Opening report page...")
    driver.get("https://cloudphone.tatateleservices.com/dialer-agent-performance-report")

    wait.until(EC.presence_of_element_located(
        (By.XPATH, "//*[contains(text(),'Last Updated At')]")
    ))

    last_text = driver.find_element(
        By.XPATH, "//*[contains(text(),'Last Updated At')]"
    ).text

    extracted = last_text.split(": ", 1)[1].replace(")", "").strip()
    last_updated = datetime.strptime(extracted, "%Y-%m-%d %H:%M:%S")

    log(f"Last Updated: {last_updated}")

    # 🛡️ Rule: Smart Refresh check (v4.0 Optimized)
    # Only refresh if outdated (> 1 hour) AND it wasn't refreshed in common session window
    is_outdated = (datetime.now() - last_updated).total_seconds() > 3600
    
    if is_outdated:
        initial_time = last_updated
        log(f"⏳ Report is outdated ({last_updated}). Refreshing...")
        send_telegram_message(f"⏳ Report is outdated ({last_updated.strftime('%H:%M')}). Refreshing...", chat_id=chat_id)
        
        driver.find_element(By.ID, "refreshButton").click()
        
        # Pulse-check every 20s instead of blind 120s sleep
        refresh_success = False
        for attempt in range(6): # Wait up to 120s (6 * 20s)
            log(f"   ⤷ Refresh Pulse Check {attempt+1}/6...")
            time.sleep(20)
            
            # Reload page to see new timestamp
            driver.refresh()
            wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Last Updated At')]")))
            
            new_text = driver.find_element(By.XPATH, "//*[contains(text(),'Last Updated At')]").text
            new_extracted = new_text.split(": ", 1)[1].replace(")", "").strip()
            new_updated = datetime.strptime(new_extracted, "%Y-%m-%d %H:%M:%S")
            
            if new_updated > initial_time:
                log(f"✅ Report refreshed successfully! New timestamp: {new_updated}")
                last_updated = new_updated
                refresh_success = True
                break
        
        if not refresh_success:
            log("⚠️ Refresh took longer than 120s or timestamp didn't update. Exporting anyway...")
            send_telegram_message("⚠️ Server refresh is slow. Exporting current state...", chat_id=chat_id)

    # Clean previous zips
    for f in glob.glob(os.path.join(REPORTS_FOLDER, "*.zip")):
        if "chromedriver" not in f.lower():
            try:
                os.remove(f)
            except: pass

    log("📥 Exporting report...")
    export_btn = wait.until(EC.element_to_be_clickable((By.ID, "exportButton")))
    driver.execute_script("arguments[0].click();", export_btn)
    
    zip_file = wait_for_download()
    return last_updated, zip_file

# =====================================
# PROCESS ZIP
# =====================================

def process_zip(zip_file):
    log(f"Processing ZIP: {zip_file}")

    with zipfile.ZipFile(zip_file, 'r') as zip_ref:
        zip_ref.extractall(REPORTS_FOLDER)

        data_files = [f for f in zip_ref.namelist()
                      if f.lower().endswith((".xlsx", ".xls", ".csv"))]

        if not data_files:
            raise ValueError("No Excel or CSV files found in ZIP")

        selected = data_files[0]
        extracted_path = os.path.join(REPORTS_FOLDER, selected)
        generated_files.append(extracted_path)

        if selected.lower().endswith(".csv"):
            df = pd.read_csv(extracted_path)
        else:
            df = pd.read_excel(extracted_path)

        report_path = os.path.join(REPORTS_FOLDER, "report.xlsx")
        df.to_excel(report_path, index=False)
        generated_files.append(report_path)

    log("report.xlsx created inside talktimereports folder")

# =====================================
# MAP + COLOR REPORT
# =====================================
def map_and_color_report(fetch_time):
    log("Creating styled Talktime report...")

    input_path = os.path.join(REPORTS_FOLDER, "talktimereport.xlsx")
    output_wb = load_workbook(input_path)
    output_ws = output_wb.active

    wb = Workbook()
    ws = wb.active
    ws.title = "Talktime Report"

    # Threshold Logic
    if fetch_time.hour < 15:
        threshold = 25
    elif fetch_time.hour < 17:
        threshold = 55
    else:
        threshold = 90

    log(f"Threshold used: {threshold} minutes")

    # Styles
    green = PatternFill(start_color="00C853", end_color="00C853", fill_type="solid")
    red = PatternFill(start_color="D50000", end_color="D50000", fill_type="solid")
    blue = PatternFill(start_color="1565C0", end_color="1565C0", fill_type="solid")
    header_blue = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")

    bold_white = Font(bold=True, color="000000") # White text for contrast
    center_align = Alignment(horizontal="center", vertical="center")

    thin = Side(style='thin')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Row 1 → TITLE
    ws.merge_cells("A1:D1")
    ws["A1"] = f"TALKTIME REPORT - {fetch_time.strftime('%d-%m-%Y %H:%M')}"
    ws["A1"].font = bold_white
    ws["A1"].alignment = center_align
    ws["A1"].fill = header_blue

    # Row 2 → DATE & TIME
    today_date = datetime.today().strftime("%d-%m-%Y")
    fetch_time_str = fetch_time.strftime("%H:%M")

    ws.merge_cells("A2:B2")
    ws.merge_cells("C2:D2")

    ws["A2"] = f"Date : {today_date}"
    ws["C2"] = f"Time : {fetch_time_str}"
    ws["A2"].font = bold_white
    ws["C2"].font = bold_white
    ws["A2"].alignment = center_align
    ws["C2"].alignment = center_align
    ws["A2"].fill = blue
    ws["C2"].fill = blue

    # Row 3 → HEADER
    headers = ["Agent Name", "Total Calls", "Total Answered Call", "Total In-Call Duration"]
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col)
        cell.value = header
        cell.fill = header_blue
        cell.font = bold_white
        cell.alignment = center_align

    # Write Data
    row_pointer = 4
    total_row_data = None

    for row in range(2, output_ws.max_row + 1):
        agent = output_ws.cell(row=row, column=1).value
        calls = output_ws.cell(row=row, column=2).value
        answered = output_ws.cell(row=row, column=3).value
        duration = output_ws.cell(row=row, column=4).value

        if not agent:
            continue

        if str(agent).strip().upper() == "TOTAL":
            total_row_data = (agent, calls, answered, duration)
            continue

        h, m, s = map(int, str(duration).split(":"))
        minutes = h * 60 + m
        fill_color = green if minutes >= threshold else red

        row_data = [agent, calls, answered, duration]
        for col in range(1, 5):
            cell = ws.cell(row=row_pointer, column=col)
            cell.value = row_data[col - 1]
            cell.fill = fill_color
            cell.alignment = center_align
        row_pointer += 1

    # TOTAL Row
    if total_row_data:
        for col in range(1, 5):
            cell = ws.cell(row=row_pointer, column=col)
            cell.value = total_row_data[col - 1]
            cell.fill = header_blue
            cell.font = bold_white
            cell.alignment = center_align
        last_row = row_pointer
    else:
        last_row = row_pointer - 1

    # Borders & Width
    for row in range(1, last_row + 1):
        for col in range(1, 5):
            ws.cell(row=row, column=col).border = border
    for col in range(1, 5):
        ws.column_dimensions[get_column_letter(col)].width = 25

    final_path = os.path.join(REPORTS_FOLDER, "final_report.xlsx")
    wb.save(final_path)
    log("final_report.xlsx created successfully")

# =====================================
# CLEANUP
# =====================================
def cleanup_generated_files():
    log("Cleanup generated files...")
    
    # Tracked files
    for file in generated_files:
        try:
            if os.path.exists(file):
                os.remove(file)
                log(f"Deleted: {os.path.basename(file)}")
        except Exception as e:
            log(f"Could not delete {file}: {e}")

    # Intermediate reports
    for pattern in ["report.xlsx", "talktimereport.xlsx"]:
        path = os.path.join(REPORTS_FOLDER, pattern)
        if os.path.exists(path):
            try:
                os.remove(path)
                log(f"Deleted: {pattern}")
            except:
                pass

    # Tata dapr files
    for file in os.listdir(REPORTS_FOLDER):
        if file.startswith("tata_"):
            try:
                os.remove(os.path.join(REPORTS_FOLDER, file))
                log(f"Deleted: {file}")
            except:
                pass

    log("Cleanup completed.")
    
def run_talktime_automation(chat_id=None):
    log("Starting automation...")
    send_telegram_message("📞 Talktime Automation Started", chat_id=chat_id)

    driver = create_driver(
        CHROMEDRIVER_PATH, 
        headless=True, 
        download_dir=REPORTS_FOLDER
    )
    wait = WebDriverWait(driver, 40)

    try:
        login(driver, wait)

        fetch_time, zip_file = fetch_refresh_export(driver, wait, chat_id=chat_id)

        process_zip(zip_file)

        # Call the refactored logic directly
        log("Running data processing...")
        report_path = os.path.join(REPORTS_FOLDER, "report.xlsx")
        output_report_path = os.path.join(REPORTS_FOLDER, "talktimereport.xlsx")
        process_talktime_report(report_path, output_report_path)

        map_and_color_report(fetch_time)

        final_path = os.path.join(REPORTS_FOLDER, "final_report.xlsx")
        send_telegram_file(final_path, chat_id=chat_id)
        send_telegram_message("✅ Talktime Automation Completed Successfully", chat_id=chat_id)

        log("Automation completed successfully!")

        # Keep some files for a moment if needed, then clean
        time.sleep(5)
        cleanup_generated_files()

    except Exception as e:
        log(f"ERROR: {str(e)}")
        send_telegram_message(f"❌ Automation Failed: {str(e)}", chat_id=chat_id)
        raise e
    finally:
        driver.quit()

if __name__ == "__main__":
    run_talktime_automation()