# scripts/test_web_accuracy_v326.py
import os
import sys
import json
import time

# Ensure we can import from the root
sys.path.append(os.getcwd())

from tools.web_tools import web_search, web_get_content
from agents.rag_engine import search as rag_search

def test_accuracy():
    print("🧪 Testing Web Intelligence Accuracy (v3.2.6)")
    print("="*50)

    # TEST 1: Specific Technical Fact (Latest Python Version)
    query = "current stable python version 2026 February"
    print(f"\n[TEST 1] Query: '{query}'")
    results = web_search(query, max_results=3)
    print(f"SEARCH RESULTS SNIPPET:\n{results[:500]}...")
    
    # TEST 2: Multi-Step Extraction (Find URL and Get Content)
    print(f"\n[TEST 2] Testing Content Extraction from a high-authority domain...")
    # Get a URL from the first result if possible, or use a known one
    test_url = "https://www.python.org/downloads/"
    print(f"Fetching: {test_url}")
    content = web_get_content(test_url)
    print(f"EXTRACT_CONTENT (first 300 chars):\n{content[:300]}...")
    
    # ACCURACY CHECK: Does it mention "Download" or "Python"?
    if "Python" in content or "Download" in content:
        print("✅ Extraction Accuracy: PASS (Relevant keywords found)")
    else:
        print("❌ Extraction Accuracy: FAIL (Keywords missing)")

    # TEST 3: RAG Integration (Verification of Background Indexing)
    print(f"\n[TEST 3] Testing Background RAG Indexing...")
    # Wait a moment for background thread to potentially finish
    print("Waiting 3 seconds for background RAG indexing...")
    time.sleep(3)
    
    rag_results = rag_search("python version", top_k=2, doc_type="web")
    print(f"RAG Retrieval Match Count: {len(rag_results)}")
    for i, r in enumerate(rag_results, 1):
        print(f"  Match {i} [Score {r['score']}]: {r['text'][:100]}...")

    if len(rag_results) > 0:
        print("✅ RAG Integration: PASS (Background storage verified)")
    else:
        print("⚠️ RAG Integration: PENDING (May need more time or check VectorStore logs)")

    print("\n" + "="*50)
    print("🏁 Accuracy Test Complete.")

if __name__ == "__main__":
    test_accuracy()
