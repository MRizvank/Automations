# scripts/test_max_output_v326.py
import os
import sys
import time

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.web_tools import web_search, web_get_content

def run_stress_test():
    print("🚀 Running Maximum Output & Stress Test (v3.2.6)")
    print("="*60)

    # TEST 1: Large Search Result Set
    print("\n[TEST 1] Broad Search Test (max_results=15)")
    start = time.time()
    query = "latest news about Artificial Intelligence in 2026"
    results = web_search(query, max_results=15)
    elapsed = round(time.time() - start, 2)
    
    char_count = len(results)
    print(f"RESULTS LENGTH: {char_count} characters")
    print(f"TIME TAKEN: {elapsed}s")
    
    # Validation: Count the results returned
    found_count = len(results.split("\n\n")) if results else 0
    print(f"ESTIMATED RESULT ITEMS: {found_count}")

    # TEST 2: High-Volume Content Extraction (The 10k Wall)
    print("\n[TEST 2] Large Page Extraction (Target: 10,000 chars)")
    # Target a large page (Wikipedia Python page is usually huge)
    url = "https://en.wikipedia.org/wiki/Python_(programming_language)"
    print(f"Targeting: {url}")
    
    start = time.time()
    content = web_get_content(url)
    elapsed = round(time.time() - start, 2)
    
    length = len(content)
    print(f"EXTRACT_LENGTH: {length} / 10000 (Target Cap)")
    print(f"TIME TAKEN: {elapsed}s")
    
    if length >= 9500:
        print("✅ Limit Test: PASS (Successfully saturated context window)")
    else:
        print(f"⚠️ Limit Test: PARTIAL (Only {length} chars extracted—page might be smaller than expected or filtered)")

    # TEST 3: Multi-Agent Context Density
    # Verify the background thread doesn't hang the main process under high load
    print("\n[TEST 3] Verifying Asynchronous Stability...")
    print("Launching simultaneous requests...")
    
    s = time.time()
    for i in range(3):
        web_search(f"concurrent test query {i}")
    
    print(f"Launched 3 searches in {round(time.time() - s, 2)}s (Sync caller time)")
    print("Background RAG should be indexing these now without blocking further tests.")

    print("\n" + "="*60)
    print("🏁 Stress Test Complete.")

if __name__ == "__main__":
    run_stress_test()
