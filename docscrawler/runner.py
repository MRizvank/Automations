import asyncio
from crawler import run_crawler
from extractor import *
from openapi_detector import detect_openapi


if __name__ == "__main__":
    base = input("Enter documentation URL: ")

    openapi = detect_openapi(base)

    if openapi:
        print("Downloading OpenAPI spec instead of crawling...")
    else:
        asyncio.run(run_crawler(base))
        print("Crawl complete. Extracting endpoints...")
        