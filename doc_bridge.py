# doc_bridge.py
# AuraBridge: Simultaneous Crawl + Extract Pipeline
# Triggers LLM extraction in real-time as pages are crawled

import asyncio
import os
import sys
import json
import logging
import time
from urllib.parse import urlparse

# Add paths for internal imports
sys.path.append(os.path.join(os.path.dirname(__file__), "docscrawler"))
sys.path.append(os.path.join(os.path.dirname(__file__), "docs_agent"))

from crawler import run_crawler
from extractor_agent import extract_with_llm
from html_parser import clean_html

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "docscrawler", "output", "raw")
OUTPUT_BASE_DIR = os.path.join(BASE_DIR, "docs_agent", "output")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(BASE_DIR, "docs_agent", "logs", f"bridge_{int(time.time())}.log")),
        logging.StreamHandler(sys.stdout)
    ]
)


class AuraBridge:
    """
    Connects the crawler to the extractor agent.
    As the crawler saves each page, AuraBridge immediately sends it
    to the LLM for structured extraction — no waiting for full crawl.
    """

    def __init__(self, url):
        self.url = url
        self.project_name = self._detect_project(url)
        self.results = []
        self.processed_count = 0
        self.error_count = 0
        self.start_time = time.time()
        self.project_dir = os.path.join(OUTPUT_BASE_DIR, self.project_name)
        os.makedirs(self.project_dir, exist_ok=True)
        self._load_results()

    def _detect_project(self, url):
        """
        Auto-detect project name from URL domain.
        
        Examples:
            https://docs.nestjs.com/     → nestjs
            https://tailwindcss.com/docs → tailwindcss
            https://docs.smartflo.com    → smartflo
        """
        parsed = urlparse(url)
        domain_parts = parsed.netloc.split('.')
        
        noise = {"www", "docs", "api", "reference", "com", "io", "ai", 
                 "net", "org", "dev", "wiki"}
        
        for part in domain_parts:
            if part.lower() not in noise and len(part) > 1:
                return part.lower()
        
        # Fallback: use first URL path segment
        path_parts = [p for p in parsed.path.split('/') if p]
        if path_parts:
            return path_parts[0].lower()
        
        return "unknown_project"

    def _load_results(self):
        path = os.path.join(self.project_dir, "structured_docs.json")
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.results = json.load(f)
                logging.info(f"Loaded {len(self.results)} existing docs for {self.project_name}")
            except:
                pass

    def _save_results(self):
        path = os.path.join(self.project_dir, "structured_docs.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2)

    async def on_file_found(self, filename):
        """Callback triggered when a new HTML file is saved by the crawler."""
        file_path = os.path.join(RAW_DIR, filename)
        
        # Check if already processed
        if any(r.get("source_file") == filename for r in self.results):
            logging.info(f"⏭️ Already processed: {filename}")
            return

        logging.info(f"Extracting: {filename}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                html = f.read()
            
            # Skip tiny pages
            if len(html) < 500:
                logging.warning(f"⏭️ Skipping {filename}: too small")
                return

            clean_text = clean_html(html)
            
            if len(clean_text.strip()) < 100:
                logging.warning(f"⏭️ Skipping {filename}: no meaningful content")
                return

            result = extract_with_llm(clean_text, filename)
            
            if result:
                result["source_file"] = filename
                result["project"] = self.project_name
                self.results.append(result)
                self._save_results()
                self.processed_count += 1
                logging.info(f"DONE [{self.processed_count}] {result.get('title', 'Untitled')}")
            else:
                self.error_count += 1
                logging.warning(f"⚠️ No data extracted from {filename}")
        except Exception as e:
            self.error_count += 1
            logging.error(f"❌ Extraction error for {filename}: {e}")

    async def start(self):
        """Run the full crawl + extract pipeline."""
        logging.info(f"{'='*60}")
        logging.info(f"AuraBridge: Simultaneous Synthesis")
        logging.info(f"Project: {self.project_name.upper()}")
        logging.info(f"URL: {self.url}")
        logging.info(f"{'='*60}")
        
        # Run crawler with our callback
        crawl_stats = await run_crawler(self.url, on_file_executed=self.on_file_found)
        
        elapsed = round(time.time() - self.start_time, 2)
        logging.info(f"\n{'='*60}")
        logging.info(f"Pipeline Complete: {self.project_name.upper()}")
        logging.info(f"  Pages crawled: {crawl_stats.get('pages_crawled', 0)}")
        logging.info(f"  Docs extracted: {self.processed_count}")
        logging.info(f"  Errors: {self.error_count}")
        logging.info(f"  Total time: {elapsed}s")
        logging.info(f"  Output: {self.project_dir}")
        logging.info(f"{'='*60}")
        
        return {
            "project": self.project_name,
            "pages_crawled": crawl_stats.get("pages_crawled", 0),
            "docs_extracted": self.processed_count,
            "errors": self.error_count,
            "elapsed_s": elapsed,
        }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_url = sys.argv[1]
    else:
        target_url = input("Enter the documentation URL to synthesize: ")
        
    bridge = AuraBridge(target_url)
    result = asyncio.run(bridge.start())
    print(f"\n📊 Final Stats: {json.dumps(result, indent=2)}")
