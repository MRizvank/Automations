# tools/web_tools.py
# 🌐 Web Intelligence Tools (v3.2.6)
# High-reliability web search with dual-engine fallback and background RAG indexing.

import requests
import json
import time
import re
import os
import threading
from core.logger import log
from core.reliability import safe_execute, structured_log
from agents.rag_engine import add_document

# Fallback Chrome Driver Path
CHROMEDRIVER_PATH = os.path.abspath(os.path.join(os.getcwd(), "drivers", "chromedriver-win64", "chromedriver.exe"))

def web_search(query, max_results=5):
    """
    Search the internet using a tiered strategy: DDGS -> Selenium -> Static.
    Optimized for low-latency response by background-indexing findings.
    """
    def _do_search():
        log(f"🔎 Web Search Start: '{query}'")
        
        # 🛡️ Rule 1: Query Validation
        # Check for generic queries or missing specific keywords
        generic_pats = [r'^intro', r'introduction', r'what is', r'^tutorial', r'^guide']
        if any(re.search(pat, query.lower()) for pat in generic_pats) or len(query.split()) < 3:
            return "🛑 REJECTED: Search query is too generic. Must include: domain, product name, and specific keywords."

        # ENGINE 1: DDGS (High speed, metasearch)
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                if results and len(results) > 0:
                    formatted = _format_results(results, "DDGS")
                    # _background_store_to_rag(query, formatted) # 🛡️ Rule 3: Disabled auto-indexing
                    log(f"✅ Web Search: SUCCESS (via DDGS)")
                    return formatted
        except Exception as e:
            log(f"⚠️ Engine 1 (DDGS) Failed: {e}")

        # ENGINE 2: Selenium (Browser Emulation - The Hammer)
        log("🔨 Falling back to Selenium/Chrome...")
        selenium_results = _selenium_search(query, max_results)
        if "failed" not in selenium_results and "failure" not in selenium_results:
            # _background_store_to_rag(query, selenium_results) # 🛡️ Rule 3: Disabled auto-indexing
            log(f"✅ Web Search: SUCCESS (via Selenium)")
            return selenium_results

        # ENGINE 3: DuckDuckGo Static HTML (Last Resort)
        log("🐢 Falling back to Static HTML extraction...")
        static_results = _static_ddg_search(query, max_results)
        if static_results:
            # _background_store_to_rag(query, static_results) # 🛡️ Rule 3: Disabled auto-indexing
            log(f"✅ Web Search: SUCCESS (via Static HTML)")
            return static_results

        return f"Web search failed to find results for '{query}'. This might be due to network blocks or rate limits."

    def _format_results(results, engine_name):
        formatted = []
        for i, r in enumerate(results, 1):
            title = r.get('title', 'No Title')
            href = r.get('href', 'No URL')
            body = r.get('body', r.get('snippet', 'No snippet available.'))
            # Use Markdown for better Telegram display
            formatted.append(f"{i}. [{title}]({href})\n   {body}")
        
        return "\n\n".join(formatted)

    def _selenium_search(q, mx):
        from core.webdriver_utils import create_driver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        driver = None
        try:
            driver = create_driver(CHROMEDRIVER_PATH, headless=True)
            # Use Google for broad coverage
            driver.get(f"https://www.google.com/search?q={q}&num={mx + 2}")
            
            # Wait for content to stabilize
            time.sleep(2)
            
            # Try multiple result patterns
            container_selectors = ["div.g", "div.VwiC3b", "div.BNeawe", "div.tF2Cxc"]
            found_elements = []
            
            for selector in container_selectors:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    found_elements = elements
                    break
            
            snippets = []
            for r in found_elements[:mx]:
                text = r.text.strip()
                if text and len(text) > 30:
                    # Clean up text
                    clean_text = re.sub(r'\s+', ' ', text).replace('\n', ' ')
                    snippets.append(f"• {clean_text}")
            
            if snippets:
                return "\n".join(snippets)
            return "No clear results found in browser."
            
        except Exception as e:
            log(f"❌ Selenium Search Error: {e}")
            return f"Browser-level search failed: {e}"
        finally:
            if driver:
                try: driver.quit()
                except: pass

    def _static_ddg_search(q, mx):
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"}
            resp = requests.get(f"https://html.duckduckgo.com/html/?q={q}", headers=headers, timeout=10)
            if resp.status_code == 200:
                # Basic regex for DDG Lite snippets
                snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', resp.text, re.DOTALL)
                if snippets:
                    return "\n".join([f"• {s.strip()}" for s in snippets[:mx]])
        except: pass
        return None

    def _background_store_to_rag(query, content):
        """Queue RAG indexing to a background thread to prevent latency in the UI/Bot."""
        def _task():
            try:
                log(f"📥 RAG: Background-indexing web findings for '{query}'...")
                add_document(content, source=f"web_search:{query}", doc_type="web")
            except Exception as e:
                log(f"⚠️ RAG indexing failed in background: {e}")
        
        threading.Thread(target=_task, daemon=True).start()

    return safe_execute(
        _do_search,
        component="web_tools",
        operation="web_search",
        max_retries=1,
        fallback_value="Web search currently unavailable.",
        notify=False
    )

def web_get_content(url):
    """Fetch raw text content from a URL with robust extraction."""
    def _do_fetch():
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        }
        
        # Fast path
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            if resp.status_code == 200:
                content = _clean_text(resp.text)
                if len(content) > 500: # 🛡️ Rule 2: Validation
                    return content
                log(f"⚠️ Content too short ({len(content)} chars) via Requests. Retrying alternative...")
        except: pass
        
        # Browser path
        log(f"🔨 Requests failed or content too short for {url}. Using Selenium...")
        from core.webdriver_utils import create_driver
        driver = None
        try:
            driver = create_driver(CHROMEDRIVER_PATH, headless=True)
            driver.get(url)
            time.sleep(3) # Wait for JS
            page_content = _clean_text(driver.page_source)
            if len(page_content) > 500: # 🛡️ Rule 2: Validation
                return page_content
            
            log(f"❌ Extraction failed: Content only {len(page_content)} chars.")
            return "🛑 FAILED: Extracted content is too short (< 500 chars). Treat as failed extraction."
        except Exception as e:
            log(f"❌ Content Extraction Error ({url}): {e}")
            return f"Failed to extract content from {url}."
        finally:
            if driver:
                try: driver.quit()
                except: pass

    def _clean_text(html):
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            # Extract main content more intelligently
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe', 'noscript']):
                tag.decompose()
            
            # Focus on paragraphs and headings
            text_blocks = []
            for tag in soup.find_all(['p', 'h1', 'h2', 'h3', 'li']):
                t = tag.get_text().strip()
                if len(t) > 20:
                    text_blocks.append(t)
            
            if not text_blocks:
                text = soup.get_text(separator=' ', strip=True)
            else:
                text = "\n".join(text_blocks)
                
            text = re.sub(r'\s+', ' ', text).strip()
            return text[:10000] # Increased for v3.2.6
        except:
            text = re.sub(r'<(script|style).*?>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<.*?>', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text[:6000]

    return safe_execute(
        _do_fetch,
        component="web_tools",
        operation="web_get_content",
        max_retries=1,
        fallback_value="Content extraction failed.",
        notify=False
    )
