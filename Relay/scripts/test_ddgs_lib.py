from duckduckgo_search import DDGS
import json

try:
    with DDGS() as ddgs:
        results = [r for r in ddgs.text("python programming", max_results=3)]
        print(json.dumps(results, indent=2))
except Exception as e:
    print(f"Error: {e}")
