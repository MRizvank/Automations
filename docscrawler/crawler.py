# crawler.py
# Universal Documentation Crawler with Queue-based concurrency and per-project isolation
import os
import json
import asyncio
import time
from urllib.parse import urlparse, urlunparse
from playwright.async_api import async_playwright

MAX_DEPTH = 10
MAX_PAGES = 500
CONCURRENCY = 8  # Parallel workers
MAX_RETRIES = 3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output", "raw")
VISITED_DIR = os.path.join(BASE_DIR, "output", "visited")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(VISITED_DIR, exist_ok=True)

class JSDocumentationCrawler:
    def __init__(self, base_url, on_file_crawled=None):
        self.base_url = base_url.rstrip("/")
        parsed_base = urlparse(base_url)
        self.domain = parsed_base.netloc
        
        # Root domain for subdomain support
        parts = self.domain.split('.')
        self.root_domain = ".".join(parts[-2:]) if len(parts) >= 2 else self.domain
        
        self.on_file_crawled = on_file_crawled
        self.pages_crawled = 0
        self.errors = 0
        self.start_time = time.time()
        
        self.visited_file = os.path.join(VISITED_DIR, f"{self.domain.replace('.', '_')}.json")
        self.visited = self._load_visited()
        
        self.queue = asyncio.Queue()
        self.crawling_tasks = set()

    def _load_visited(self):
        if os.path.exists(self.visited_file):
            try:
                with open(self.visited_file, "r") as f:
                    return set(json.load(f))
            except:
                pass
        return set()

    def _save_visited(self):
        with open(self.visited_file, "w") as f:
            json.dump(list(self.visited), f, indent=2)

    def normalize_url(self, url):
        try:
            parsed = urlparse(url)
            netloc = parsed.netloc.lower()
            path = parsed.path.rstrip("/") or "/"
            return f"https://{netloc}{path}"
        except:
            return url.lower()

    def is_same_domain(self, url):
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower().endswith(self.root_domain.lower())
        except:
            return False

    def _is_useful_page(self, url):
        skip_patterns = [
            '/cdn-cgi/', '/assets/', '/static/', '/_next/',
            '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico',
            '.css', '.js', '.woff', '.woff2', '.ttf',
            '.pdf', '.zip', '.tar', '.gz',
            '/login', '/signup', '/auth', '/pricing',
            '/blog/', '/changelog/', '/support/ticket',
        ]
        url_lower = url.lower()
        return not any(pattern in url_lower for pattern in skip_patterns)

    async def worker(self, browser_context):
        while True:
            url, depth = await self.queue.get()
            try:
                if depth > MAX_DEPTH or self.pages_crawled >= MAX_PAGES:
                    continue

                normalized_url = self.normalize_url(url)
                if normalized_url in self.visited:
                    continue

                # Immediately mark as visited to prevent other workers from picking it up
                self.visited.add(normalized_url)
                self.pages_crawled += 1
                self._save_visited()

                print(f"[{self.pages_crawled}/{MAX_PAGES}] Crawling (D{depth}): {normalized_url}")
                
                page = await browser_context.new_page()
                # Auto-dismiss dialogs
                page.on("dialog", lambda dialog: asyncio.create_task(dialog.dismiss()))
                
                success = False
                for attempt in range(1, MAX_RETRIES + 1):
                    try:
                        await page.goto(normalized_url, timeout=60000, wait_until="networkidle")
                        await page.wait_for_timeout(2000)
                        
                        # Scroll
                        await page.evaluate("window.scrollTo(0, document.body.scrollHeight/2)")
                        await page.wait_for_timeout(500)
                        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        await page.wait_for_timeout(1000)

                        content = await page.content()
                        
                        filename = normalized_url.replace("https://", "").replace("http://", "").replace("/", "_").replace(":", "")
                        if not filename.endswith(".html"):
                            filename += ".html"
                        filename = f"{self.domain.replace('.','_')}_{filename}"
                        filepath = os.path.join(OUTPUT_DIR, filename)

                        with open(filepath, "w", encoding="utf-8") as f:
                            f.write(content)

                        if self.on_file_crawled:
                            # Start extraction task without waiting
                            asyncio.create_task(self.on_file_crawled(filename))

                        # Discover links
                        link_locators = page.locator("a[href]")
                        links = await link_locators.evaluate_all("elements => elements.map(e => e.href)")

                        for link in links:
                            clean_link = self.normalize_url(link)
                            if self.is_same_domain(clean_link) and clean_link not in self.visited:
                                await self.queue.put((clean_link, depth + 1))

                        success = True
                        break
                    except Exception as e:
                        if attempt == MAX_RETRIES:
                            print(f"  FAILED {normalized_url}: {e}")
                            self.errors += 1
                        await asyncio.sleep(2)
                
                await page.close()
            except Exception as e:
                print(f"  Worker Error: {e}")
            finally:
                self.queue.task_done()

    async def run(self, browser):
        # Create a single context for all workers
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        # Block assets
        await context.route("**/*.{png,jpg,jpeg,gif,svg,ico,woff,woff2,ttf,mp4,webm,ogg,mp3,wav}", lambda route: route.abort())

        # Start workers
        workers = [asyncio.create_task(self.worker(context)) for _ in range(CONCURRENCY)]
        
        # Put initial URL
        await self.queue.put((self.base_url, 0))
        
        # Wait for queue to be empty
        # We also need a timeout or a way to stop if it's taking too long
        try:
            # Wait for all current tasks in the queue to be processed
            await asyncio.wait_for(self.queue.join(), timeout=1800) # 30 min max per crawl
        except asyncio.TimeoutError:
            print("⚠️ Crawl timed out after 30 minutes")

        # Cancel workers
        for w in workers:
            w.cancel()
        
        await context.close()

    def get_stats(self):
        elapsed = round(time.time() - self.start_time, 2)
        return {
            "pages_crawled": self.pages_crawled,
            "errors": self.errors,
            "elapsed_s": elapsed,
            "domain": self.domain,
        }

async def run_crawler(base_url, on_file_executed=None):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        crawler = JSDocumentationCrawler(base_url, on_file_crawled=on_file_executed)
        await crawler.run(browser)
        stats = crawler.get_stats()
        print(f"\nCrawl Complete: {stats['pages_crawled']} pages in {stats['elapsed_s']}s")
        await browser.close()
        return stats

if __name__ == "__main__":
    import sys
    base = sys.argv[1] if len(sys.argv) > 1 else input("Enter documentation URL: ")
    asyncio.run(run_crawler(base))