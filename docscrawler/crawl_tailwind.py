import asyncio
import os
import sys

# Add current dir to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from crawler import run_crawler

if __name__ == "__main__":
    url = "https://tailwindcss.com/plus/ui-blocks/documentation"
    asyncio.run(run_crawler(url))
    print(f"Extraction of {url} complete.")
