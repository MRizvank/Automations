# debug_web_v2.py
import os
import sys
import json

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.web_tools import web_search

queries = ["Python news 2026", "Weather in London", "Ollama latest version"]

for q in queries:
    print(f"\n--- Testing Query: {q} ---")
    result = web_search(q)
    print(f"RESULT:\n{result}")
