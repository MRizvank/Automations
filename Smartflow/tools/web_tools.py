# tools/web_tools.py
# 🌐 Web Intelligence Tools (v5.0.0)
# Full-spectrum web search with:
#   - LLM-powered query enrichment & context injection
#   - Multi-engine tiered search (DDGS → Selenium → Static)
#   - Intelligent result summarization via LLM
#   - Automatic RAG indexing for high-quality findings
#   - Persistent search history for future reference
#   - Structured output with executive summaries

import requests
import json
import time
import re
import os
import threading
import hashlib
from pathlib import Path
from datetime import datetime
from core.logger import log
from core.reliability import safe_execute, structured_log

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
SEARCH_HISTORY_FILE = BASE_DIR / "data" / "search_history.jsonl"
SEARCH_HISTORY_SUMMARY_FILE = BASE_DIR / "data" / "search_summaries.json"

# Ensure data directory exists
os.makedirs(BASE_DIR / "data", exist_ok=True)

# Fallback Chrome Driver Path
CHROMEDRIVER_PATH = os.path.abspath(os.path.join(os.getcwd(), "drivers", "chromedriver-win64", "chromedriver.exe"))

# 🛡️ Global Tool State: Prevent search loops
_search_counter = {"count": 0, "last_time": 0}
_SEARCH_COOLDOWN = 180  # Cooldown resets if session is idle
_SEARCH_BURST_LIMIT = 5  # Increased from 2 to allow deeper research

# Query enrichment templates by domain
_QUERY_TEMPLATES = {
    "technical": "{query} documentation tutorial guide best practices",
    "api": "{query} API reference endpoints examples authentication",
    "error": "{query} solution fix resolve troubleshooting",
    "market": "{query} market analysis trends 2024 2025 statistics",
    "news": "{query} latest news updates announcement",
    "general": "{query} comprehensive overview explanation",
}

# ==========================================
# SEARCH HISTORY MANAGEMENT
# ==========================================

_history_lock = threading.Lock()

def _save_search_record(query, enriched_query, results_raw, summary, engine_used, success):
    """Persist a search record to disk for future reference."""
    record = {
        "id": hashlib.md5(f"{query}{time.time()}".encode()).hexdigest()[:12],
        "timestamp": datetime.now().isoformat(),
        "original_query": query,
        "enriched_query": enriched_query,
        "engine": engine_used,
        "success": success,
        "result_count": len(results_raw) if isinstance(results_raw, list) else 1,
        "summary": summary[:2000] if summary else "",
        "raw_preview": str(results_raw)[:500] if results_raw else "",
    }
    
    def _write():
        with _history_lock:
            try:
                with open(SEARCH_HISTORY_FILE, "a", encoding="utf-8") as f:
                    f.write(json.dumps(record) + "\n")
            except Exception as e:
                log(f"⚠️ Search history write error: {e}")
    
    threading.Thread(target=_write, daemon=True).start()
    return record["id"]


def get_search_history(limit=20, query_filter=None):
    """Retrieve recent search history for reference and learning.
    
    Args:
        limit: Max number of records to return
        query_filter: Optional keyword to filter searches
    
    Returns:
        List of search records, newest first
    """
    try:
        if not SEARCH_HISTORY_FILE.exists():
            return []
        
        records = []
        with open(SEARCH_HISTORY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    if query_filter:
                        if query_filter.lower() not in record.get("original_query", "").lower():
                            continue
                    records.append(record)
                except:
                    continue
        
        # Return most recent first
        records.reverse()
        return records[:limit]
    except Exception as e:
        log(f"⚠️ Search history read error: {e}")
        return []


def clear_search_history():
    """Clear all search history."""
    try:
        if SEARCH_HISTORY_FILE.exists():
            os.remove(SEARCH_HISTORY_FILE)
        return {"status": "cleared"}
    except Exception as e:
        return {"error": str(e)}


# ==========================================
# QUERY ENRICHMENT ENGINE
# ==========================================

def _detect_query_domain(query):
    """Classify a query into a domain for targeted enrichment."""
    q_lower = query.lower()
    
    # Error/debugging queries
    if any(kw in q_lower for kw in ["error", "bug", "fix", "traceback", "exception", "crash", "fail"]):
        return "error"
    
    # API/technical documentation
    if any(kw in q_lower for kw in ["api", "endpoint", "sdk", "library", "package", "module"]):
        return "api"
    
    # Market/business intelligence
    if any(kw in q_lower for kw in ["market", "trend", "stock", "invest", "revenue", "growth", "industry"]):
        return "market"
    
    # News/current events
    if any(kw in q_lower for kw in ["news", "latest", "announce", "release", "update", "launch"]):
        return "news"
    
    # Technical/development
    if any(kw in q_lower for kw in ["python", "javascript", "code", "implement", "build", "deploy", "docker", "nginx"]):
        return "technical"
    
    return "general"


def _enrich_query(query, context=None):
    """
    Enrich a search query using LLM-powered context injection.
    Adds domain-specific keywords and context to maximize result quality.
    
    Args:
        query: Original user query
        context: Optional additional context (e.g. from chat history)
    
    Returns:
        tuple of (enriched_query, domain)
    """
    domain = _detect_query_domain(query)
    
    # Step 1: Template-based enrichment (fast, no LLM needed)
    template = _QUERY_TEMPLATES.get(domain, _QUERY_TEMPLATES["general"])
    template_enriched = template.format(query=query)
    
    # Step 2: LLM-powered query refinement (if query seems complex or ambiguous)
    word_count = len(query.split())
    llm_enriched = None
    
    if word_count >= 3:  # Only use LLM for queries with enough substance
        try:
            from services.llm_service import call_model, FAST_MODEL
            
            enrichment_prompt = f"""You are a search query optimizer. Your job is to transform a user's search query into the most effective web search query possible.

RULES:
1. Add relevant technical keywords and synonyms
2. Include the current year context (2025/2026) if time-relevant
3. Keep the query under 15 words
4. Focus on high-signal terms that improve search precision
5. Remove filler words
6. Return ONLY the optimized query, nothing else

Original query: {query}
{f'Additional context: {context}' if context else ''}
Domain: {domain}

Optimized search query:"""

            result = call_model(FAST_MODEL, enrichment_prompt, num_predict=60, timeout=15)
            raw_response = result.get("response", "").strip()
            
            # Clean LLM output (remove quotes, explanations, etc.)
            cleaned = raw_response.split("\n")[0].strip().strip('"\'')
            if cleaned and len(cleaned) > 5 and len(cleaned) < 200:
                llm_enriched = cleaned
                log(f"🧠 Query Enrichment: '{query}' → '{llm_enriched}'")
        except Exception as e:
            log(f"⚠️ LLM enrichment failed (using template): {e}")
    
    # Use LLM output if available, otherwise fall back to template
    final_query = llm_enriched or template_enriched
    
    # Ensure original query terms are preserved (don't drift too far)
    original_terms = set(query.lower().split())
    final_terms = set(final_query.lower().split())
    
    # If LLM drifted too far (< 30% term overlap), fall back to template
    if llm_enriched and original_terms:
        overlap = len(original_terms & final_terms) / len(original_terms)
        if overlap < 0.3:
            log(f"⚠️ LLM query drifted too far ({overlap:.0%} overlap). Using template.")
            final_query = template_enriched
    
    return final_query, domain


# ==========================================
# RESULT SUMMARIZATION ENGINE
# ==========================================

def _summarize_results(query, raw_results, domain="general"):
    """
    Use LLM to create an intelligent summary of search results.
    Extracts key findings, filters noise, and structures output.
    
    Args:
        query: The original search query
        raw_results: Raw search result text
        domain: Query domain for specialized summarization
    
    Returns:
        Structured summary string
    """
    if not raw_results or len(str(raw_results)) < 100:
        return raw_results
    
    try:
        from services.llm_service import call_model, FAST_MODEL
        
        # Domain-specific extraction instructions
        domain_instructions = {
            "technical": "Focus on: code examples, API calls, configuration steps, version requirements.",
            "error": "Focus on: root cause, solution steps, affected versions, workarounds.",
            "api": "Focus on: endpoints, authentication methods, request/response formats, rate limits.",
            "market": "Focus on: key statistics, growth rates, market size, trends, forecasts.",
            "news": "Focus on: key facts, dates, impact, involved parties.",
            "general": "Focus on: factual information, key concepts, practical takeaways.",
        }
        
        domain_focus = domain_instructions.get(domain, domain_instructions["general"])
        
        summarize_prompt = f"""You are an expert research analyst. Summarize the following web search results into a structured intelligence brief.

QUERY: {query}
DOMAIN: {domain}
EXTRACTION FOCUS: {domain_focus}

RAW SEARCH RESULTS:
{str(raw_results)[:4000]}

PRODUCE THIS EXACT FORMAT:

📋 **Executive Summary**
[2-3 sentence overview of key findings]

🔍 **Key Findings**
• [Finding 1 with specific data/facts]
• [Finding 2 with specific data/facts]  
• [Finding 3 with specific data/facts]
• [Additional findings if relevant]

⚡ **Actionable Insights**
• [Practical takeaway 1]
• [Practical takeaway 2]

📎 **Source Quality**: [High/Medium/Low] — [Brief assessment]

RULES:
- Include SPECIFIC numbers, names, dates — not vague statements
- If data is insufficient, say "Insufficient data" for that section
- Maximum 500 words total
- Do NOT hallucinate facts not present in the search results"""

        result = call_model(FAST_MODEL, summarize_prompt, num_predict=600, timeout=30)
        summary = result.get("response", "").strip()
        
        if summary and len(summary) > 50:
            log(f"📊 Result summarized: {len(str(raw_results))} chars → {len(summary)} chars")
            return summary
        
    except Exception as e:
        log(f"⚠️ Summarization failed (returning raw): {e}")
    
    return raw_results


# ==========================================
# CORE SEARCH ENGINE (Multi-Tier)
# ==========================================

def web_search(query, max_results=5, enrich=True, summarize=True, context=None):
    """
    Search the internet using an intelligent multi-tier strategy.
    
    Pipeline: Query Enrichment → Multi-Engine Search → Result Summarization → RAG Indexing → History
    
    Args:
        query: Search query string
        max_results: Maximum number of results to fetch
        enrich: Whether to use LLM query enrichment
        summarize: Whether to summarize results via LLM
        context: Optional context for better query enrichment
    
    Returns:
        Structured search results with summary
    """
    def _do_search():
        global _search_counter
        log(f"🔎 Web Search v5.0 Start: '{query}'")
        
        # 🕒 Search Burst Guard
        now = time.time()
        if now - _search_counter["last_time"] > _SEARCH_COOLDOWN:
            _search_counter["count"] = 0
            
        if _search_counter["count"] >= _SEARCH_BURST_LIMIT:
            log(f"🛑 Web Search Throttled: Max {_SEARCH_BURST_LIMIT} searches in burst reached.")
            return "🛑 QUOTA EXCEEDED: Search limit reached. Use RAG or conclude based on existing findings."
            
        _search_counter["last_time"] = now
        _search_counter["count"] += 1

        # 🛡️ Query Validation
        query_lower = query.lower().strip()
        word_count = len(query_lower.split())
        has_domain = re.search(r'\.[a-z]{2,}(\/|$)', query_lower) or "site:" in query_lower

        if word_count == 1 and not has_domain:
            return "🛑 REJECTED: Query too broad. Please provide more specific keywords."

        # ========================================
        # PHASE 1: QUERY ENRICHMENT
        # ========================================
        if enrich:
            enriched_query, domain = _enrich_query(query, context)
        else:
            enriched_query = query
            domain = _detect_query_domain(query)
        
        log(f"🌍 Searching [{domain.upper()}]: {enriched_query}")
        
        # ========================================
        # PHASE 2: MULTI-ENGINE SEARCH
        # ========================================
        raw_results = None
        raw_results_list = []
        engine_used = "none"
        
        # ENGINE 1: DDGS (High speed, metasearch)
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(enriched_query, max_results=max_results))
                if results and len(results) > 0:
                    raw_results_list = results
                    raw_results = _format_results(results, "DDGS")
                    engine_used = "DDGS"
                    log(f"✅ Engine 1 (DDGS): {len(results)} results")
        except Exception as e:
            log(f"⚠️ Engine 1 (DDGS) Failed: {e}")

        # ENGINE 2: Selenium (Browser Emulation)
        if not raw_results:
            log("🔨 Falling back to Selenium/Chrome...")
            selenium_results = _selenium_search(enriched_query, max_results)
            if selenium_results and "failed" not in selenium_results.lower() and "failure" not in selenium_results.lower():
                raw_results = selenium_results
                engine_used = "Selenium"
                log(f"✅ Engine 2 (Selenium): Success")

        # ENGINE 3: DuckDuckGo Static HTML (Last Resort)
        if not raw_results:
            log("🐢 Falling back to Static HTML extraction...")
            static_results = _static_ddg_search(enriched_query, max_results)
            if static_results:
                raw_results = static_results
                engine_used = "Static"
                log(f"✅ Engine 3 (Static HTML): Success")

        if not raw_results:
            _save_search_record(query, enriched_query, None, "", "failed", False)
            return f"Web search failed to find results for '{query}'. This might be due to network blocks or rate limits."

        # ========================================
        # PHASE 3: RESULT SUMMARIZATION
        # ========================================
        if summarize:
            summary = _summarize_results(query, raw_results, domain)
        else:
            summary = raw_results
        
        # ========================================
        # PHASE 4: RAG INDEXING (Smart Auto-Index)
        # ========================================
        _smart_rag_index(query, raw_results, domain, engine_used)
        
        # ========================================
        # PHASE 5: PERSISTANCE & HISTORY
        # ========================================
        search_id = _save_search_record(
            query, enriched_query, raw_results_list or raw_results, 
            summary, engine_used, True
        )
        
        # ========================================
        # PHASE 6: STRUCTURED OUTPUT
        # ========================================
        output = _build_structured_output(query, enriched_query, summary, raw_results, engine_used, domain, search_id)
        
        log(f"✅ Web Search Complete [{engine_used}] | Query: '{query}' | Domain: {domain}")
        return output

    return safe_execute(
        _do_search,
        component="web_tools",
        operation="web_search",
        max_retries=1,
        fallback_value="Web search currently unavailable.",
        notify=False
    )


def _build_structured_output(query, enriched_query, summary, raw_results, engine, domain, search_id):
    """Build the final structured output combining all intelligence layers."""
    header = f"🔎 **Web Intelligence Report**\n📌 Query: `{query}`\n🏷️ Domain: {domain.upper()} | 🔧 Engine: {engine}\n"
    
    # If summary differs from raw (meaning LLM summarized it), show summary
    if summary != raw_results:
        output = f"{header}\n{summary}"
    else:
        output = f"{header}\n{raw_results}"
    
    # Add enrichment note if query was modified
    if enriched_query != query:
        output += f"\n\n💡 _Enriched query: `{enriched_query[:100]}`_"
    
    output += f"\n🔖 _Search ID: {search_id} | Saved to history_"
    
    return output


# ==========================================
# RESULT FORMATTERS
# ==========================================

def _format_results(results, engine_name):
    """Format raw search results into readable text."""
    formatted = []
    for i, r in enumerate(results, 1):
        title = r.get('title', 'No Title')
        href = r.get('href', 'No URL')
        body = r.get('body', r.get('snippet', 'No snippet available.'))
        formatted.append(f"{i}. [{title}]({href})\n   {body}")
    
    return "\n\n".join(formatted)


def _selenium_search(q, mx):
    """Browser-based search using Selenium."""
    from core.webdriver_utils import create_driver
    from selenium.webdriver.common.by import By
    
    driver = None
    try:
        driver = create_driver(CHROMEDRIVER_PATH, headless=True)
        driver.get(f"https://www.google.com/search?q={q}&num={mx + 2}")
        time.sleep(2)
        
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
                clean_text = re.sub(r'\s+', ' ', text).replace('\n', ' ')
                snippets.append(f"• {clean_text}")
        
        if snippets:
            return "\n".join(snippets)
        return None
        
    except Exception as e:
        log(f"❌ Selenium Search Error: {e}")
        return None
    finally:
        if driver:
            try: driver.quit()
            except: pass


def _static_ddg_search(q, mx):
    """Static DuckDuckGo HTML scraper as last resort."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"}
        resp = requests.get(f"https://html.duckduckgo.com/html/?q={q}", headers=headers, timeout=10)
        if resp.status_code == 200:
            snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', resp.text, re.DOTALL)
            if snippets:
                return "\n".join([f"• {s.strip()}" for s in snippets[:mx]])
    except:
        pass
    return None


# ==========================================
# SMART RAG INDEXING
# ==========================================

def _smart_rag_index(query, content, domain, engine):
    """
    Intelligently decide whether to index search results into RAG.
    Only indexes high-quality, substantial content worth remembering.
    """
    content_str = str(content)
    
    # Quality gates
    if len(content_str) < 500:
        log(f"🛡️ RAG Skip: Content too short ({len(content_str)} chars)")
        return
    
    # Don't index error messages or failure states
    noise_indicators = ["failed", "error", "blocked", "timeout", "quota exceeded", "rejected"]
    if any(indicator in content_str.lower()[:200] for indicator in noise_indicators):
        log(f"🛡️ RAG Skip: Content appears to be an error/noise")
        return
    
    # Domain-based quality scoring
    quality_score = 5  # Base score
    if domain in ["technical", "api"]:
        quality_score += 2  # Technical content is more reindex-worthy
    if len(content_str) > 2000:
        quality_score += 1
    if engine == "DDGS":
        quality_score += 1  # Structured results are higher quality
    
    if quality_score >= 6:
        def _index_task():
            try:
                from agents.rag_engine import add_document
                
                # Create enriched document with metadata
                doc_text = f"[Web Research: {query}]\n[Domain: {domain} | Engine: {engine}]\n[Timestamp: {datetime.now().isoformat()}]\n\n{content_str[:8000]}"
                
                add_document(
                    doc_text,
                    source=f"web_search:{query[:80]}",
                    doc_type="web_intelligence",
                    metadata={
                        "topic": query,
                        "domain": domain,
                        "engine": engine,
                        "quality_score": quality_score,
                        "timestamp": time.time(),
                        "version": "5.0"
                    },
                    relevance_confirmed=True
                )
                log(f"📥 RAG: Indexed web findings for '{query}' (score: {quality_score})")
            except Exception as e:
                log(f"⚠️ RAG indexing failed: {e}")
        
        threading.Thread(target=_index_task, daemon=True).start()
    else:
        log(f"🛡️ RAG Skip: Quality score {quality_score} below threshold 6")


# ==========================================
# CONTENT EXTRACTION (Enhanced)
# ==========================================

def web_get_content(url, summarize_content=True):
    """
    Fetch and extract content from a URL with intelligent summarization.
    
    Args:
        url: The URL to fetch
        summarize_content: Whether to summarize the extracted content
    
    Returns:
        Extracted (and optionally summarized) content
    """
    def _do_fetch():
        # 🛡️ SSRF & Protocol Gate
        url_lower = url.lower().strip()
        if not url_lower.startswith(("http://", "https://")):
            return "🛑 SECURITY REJECTION: Invalid protocol. Only http/https are allowed."
        
        blocked_hosts = ["localhost", "127.0.0.1", "0.0.0.0", "169.254.", "192.168.", "10."]
        host_part = url_lower.split("//")[-1].split("/")[0]
        for blocked in blocked_hosts:
            if blocked in host_part:
                return f"🛑 SECURITY REJECTION: Access to internal host '{blocked}' is strictly blocked."

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        }
        
        # Method 1: Requests (Standard)
        content = None
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200:
                content = _clean_text(resp.text)
                if len(content) >= 800:
                    log(f"✅ Content extracted via requests: {len(content)} chars")
        except:
            pass
        
        # Method 2: Selenium (JS-heavy sites)
        if not content or len(content) < 800:
            log(f"🔨 Trying Selenium extraction for {url}...")
            from core.webdriver_utils import create_driver
            driver = None
            try:
                driver = create_driver(CHROMEDRIVER_PATH, headless=True)
                driver.get(url)
                time.sleep(4)
                page_content = _clean_text(driver.page_source)
                
                if len(page_content) >= 800:
                    content = page_content
                    log(f"✅ Content extracted via Selenium: {len(content)} chars")
            except Exception as e:
                log(f"❌ Selenium extraction error: {e}")
            finally:
                if driver:
                    try: driver.quit()
                    except: pass
        
        if not content or len(content) < 800:
            return "🛑 FAILED: Extracted content is too short (< 800 chars). Treat as invalid signal."
        
        # Summarize if requested
        if summarize_content and len(content) > 2000:
            # Extract page title for context
            title = url.split("/")[-1].replace("-", " ").replace("_", " ") if "/" in url else "web content"
            summary = _summarize_results(f"Content from {title}", content, _detect_query_domain(title))
            
            # Return both summary and truncated raw for completeness
            return f"📄 **Content Summary** (from {url})\n\n{summary}\n\n---\n_Raw Content ({len(content)} chars) available in RAG_"
        
        return content

    return safe_execute(
        _do_fetch,
        component="web_tools",
        operation="web_get_content",
        max_retries=1,
        fallback_value="Content extraction failed protocol validation.",
        notify=False
    )


def _clean_text(html):
    """Extract clean text from HTML, focusing on content blocks."""
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove non-content elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe', 'noscript', 'form', 'svg', 'img']):
            tag.decompose()
        
        # Target content blocks (prioritized extraction)
        text_blocks = []
        
        # Priority 1: Main content areas
        main_content = soup.find(['main', 'article']) or soup.find(class_=re.compile(r'(content|article|post|entry|body)', re.I))
        if main_content:
            for tag in main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'li', 'code', 'pre', 'td', 'th', 'blockquote']):
                t = tag.get_text().strip()
                if len(t) > 20:
                    text_blocks.append(t)
        
        # Priority 2: All content tags if main content insufficient
        if len("\n".join(text_blocks)) < 800:
            text_blocks = []
            for tag in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'li', 'code', 'pre', 'td', 'th', 'blockquote']):
                t = tag.get_text().strip()
                if len(t) > 20:
                    text_blocks.append(t)
        
        # Priority 3: Full text extraction as fallback
        if not text_blocks:
            text = soup.get_text(separator=' ', strip=True)
        else:
            text = "\n".join(text_blocks)
            
        text = re.sub(r'\s+', ' ', text).strip()
        return text[:15000]  # Extended cap for deep content
    except:
        text = re.sub(r'<(script|style).*?>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<.*?>', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text[:10000]


# ==========================================
# DEEP RESEARCH (Multi-Step)
# ==========================================

def web_deep_research(query, max_searches=3, context=None):
    """
    Perform a multi-step deep research on a topic.
    Combines multiple searches, content extraction, and synthesis.
    
    Args:
        query: The research topic
        max_searches: Maximum number of search iterations
        context: Optional context from previous research
    
    Returns:
        Comprehensive research report
    """
    def _do_research():
        log(f"🔬 Deep Research starting: '{query}'")
        
        all_findings = []
        search_queries = [query]
        
        # Phase 1: Initial broad search
        initial_result = web_search(query, max_results=5, enrich=True, summarize=False, context=context)
        all_findings.append(f"### Search 1: {query}\n{initial_result}")
        
        # Phase 2: Generate follow-up queries using LLM
        if max_searches > 1:
            try:
                from services.llm_service import call_model, FAST_MODEL
                
                followup_prompt = f"""Based on these initial search results about "{query}", suggest {min(max_searches - 1, 2)} follow-up search queries that would deepen the research.

Initial findings:
{str(initial_result)[:2000]}

Return ONLY the follow-up queries, one per line. No numbering or explanation."""

                result = call_model(FAST_MODEL, followup_prompt, num_predict=100, timeout=15)
                followup_text = result.get("response", "").strip()
                
                followup_queries = [q.strip().strip("-•123456789. ") for q in followup_text.split("\n") if q.strip() and len(q.strip()) > 5]
                search_queries.extend(followup_queries[:max_searches - 1])
                
            except Exception as e:
                log(f"⚠️ Follow-up query generation failed: {e}")
        
        # Phase 3: Execute follow-up searches
        for i, fq in enumerate(search_queries[1:], 2):
            log(f"🔬 Deep Research search {i}/{len(search_queries)}: {fq}")
            result = web_search(fq, max_results=3, enrich=True, summarize=False, context=query)
            all_findings.append(f"### Search {i}: {fq}\n{result}")
            time.sleep(1)  # Rate limiting
        
        # Phase 4: Synthesize all findings
        combined = "\n\n".join(all_findings)
        synthesis = _summarize_results(
            f"Comprehensive research: {query}",
            combined,
            _detect_query_domain(query)
        )
        
        # Save comprehensive research to RAG  
        _smart_rag_index(f"Deep Research: {query}", combined, _detect_query_domain(query), "DeepResearch")
        
        output = (
            f"🔬 **Deep Research Report**\n"
            f"📌 Topic: `{query}`\n"
            f"🔄 Searches performed: {len(search_queries)}\n\n"
            f"{synthesis}\n\n"
            f"---\n"
            f"_Follow-up queries: {', '.join(search_queries[1:]) if len(search_queries) > 1 else 'None'}_"
        )
        
        log(f"✅ Deep Research complete: {len(search_queries)} searches, {len(combined)} chars total")
        return output
    
    return safe_execute(
        _do_research,
        component="web_tools",
        operation="web_deep_research",
        max_retries=0,
        fallback_value="Deep research failed. Try individual web searches.",
        notify=False
    )


# ==========================================
# PHASE 5: CONTROLLED RAG INDEXING
# ==========================================

def validate_and_index_rag(query, content, relevance_score, source):
    """
    PHASE 5: CONTROLLED RAG INDEXING
    Only index high-value, validated content.
    """
    try:
        from agents.rag_engine import add_document
        
        content_len = len(content)
        if content_len > 1500 and relevance_score >= 7:
            log(f"📥 RAG: Validated check passed ({content_len} chars, Score {relevance_score}). Indexing...")
            
            def _index_thread():
                try:
                    add_document(
                        content, 
                        source=source, 
                        doc_type="validated_web",
                        metadata={
                            "topic": query,
                            "relevance": relevance_score,
                            "timestamp": time.time(),
                            "protocol_version": "5.0"
                        },
                        relevance_confirmed=True
                    )
                except Exception as e:
                    log(f"⚠️ RAG Background Indexing error: {e}")
            
            threading.Thread(target=_index_thread, daemon=True).start()
            return True
        else:
            log(f"🛡️ RAG Indexing Gate: Content rejected (Length: {content_len}, Score: {relevance_score})")
            return False
    except Exception as e:
        log(f"⚠️ RAG Gate logic error: {e}")
        return False
