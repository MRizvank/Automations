from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import os
from webdriver_manager.chrome import ChromeDriverManager

import psutil
from core.logger import log

def get_optimized_chrome_options(headless=True, download_dir=None):
    """
    Returns Chrome options tuned for memory efficiency and stability.
    """
    options = Options()
    
    if headless:
        options.add_argument("--headless=new")
        
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-default-apps")
    options.add_argument("--disable-sync")
    options.add_argument("--mute-audio")
    options.add_argument("--no-first-run")
    options.add_argument("--dns-prefetch-disable")
    
    # Memory optimization: Aggressive disk cache removal
    options.add_argument("--disk-cache-size=1")
    options.add_argument("--media-cache-size=1")
    
    # PERFORMANCE: Disable images and unnecessary features via prefs
    prefs = {
        "profile.managed_default_content_settings.images": 2,
        "profile.default_content_setting_values.notifications": 2,
        "profile.managed_default_content_settings.stylesheets": 2,
        "profile.managed_default_content_settings.cookies": 1,
        "profile.managed_default_content_settings.plugins": 2,
        "profile.managed_default_content_settings.popups": 2,
        "profile.managed_default_content_settings.geolocation": 2,
        "profile.managed_default_content_settings.media_stream": 2,
    }
    
    if download_dir:
        prefs["download.default_directory"] = download_dir
        prefs["download.prompt_for_download"] = False
        prefs["download.directory_upgrade"] = True
        prefs["safebrowsing.enabled"] = True

    options.add_experimental_option("prefs", prefs)
    
    # Suppress logs
    options.add_argument("--log-level=3")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])
    
    return options

def cleanup_orphans():
    """Kills orphaned chromedriver and chrome processes to free up RAM."""
    log("🧹 Cleaning up orphaned browser processes...")
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info['name'].lower()
            if "chromedriver" in name or ("chrome" in name and proc.parent() is None):
                # Only kill chrome if it's an orphan (no parent) or specifically chromedriver
                proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

def create_driver(chromedriver_path=None, headless=True, download_dir=None):
    """
    Creates an optimized Chrome driver instance after cleaning orphans.
    Automatically manages ChromeDriver version if path is not provided or invalid.
    """
    try:
        cleanup_orphans()
    except: pass
    
    options = get_optimized_chrome_options(headless, download_dir)
    
    try:
        # Try to use the manager first to ensure version compatibility
        log("🚀 Initializing ChromeDriver via Manager...")
        driver_path = ChromeDriverManager().install()
        service = Service(driver_path)
        return webdriver.Chrome(service=service, options=options)
    except Exception as e:
        log(f"⚠️ Manager failed: {e}. Falling back to provided path: {chromedriver_path}")
        if chromedriver_path and os.path.exists(chromedriver_path):
            service = Service(chromedriver_path)
            return webdriver.Chrome(service=service, options=options)
        else:
            raise Exception("Could not initialize ChromeDriver: Manager failed and no valid local path provided.")
