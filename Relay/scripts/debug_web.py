# debug_web.py
import requests
import os
import sys

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.web_tools import web_search

print("Testing direct search for 'Python'...")
res = web_search("Python")
print(f"RESULT:\n{res}")

# If we get a generic error, let's see the raw HTML status
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}
resp = requests.get(f"https://html.duckduckgo.com/html/?q=Python", headers=headers)
print(f"Status: {resp.status_code}")
print(f"HTML Snippet (first 500 chars):\n{resp.text[:500]}")
