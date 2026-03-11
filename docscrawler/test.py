from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("https://docs.smartflo.tatatelebusiness.com/reference/introduction-to-apis-1")
    print(page.title())
    browser.close()