import json
import os
from memory.vector_store import store
from core.logger import log

DOCS_PATH = r"c:\Users\Finsera\Desktop\git\Automations\docscrawler\output\structured.json"

def index_docs():
    if not os.path.exists(DOCS_PATH):
        log(f"Docs not found at {DOCS_PATH}")
        return

    try:
        with open(DOCS_PATH, "r", encoding="utf-8") as f:
            docs = json.load(f)
    except Exception as e:
        log(f"Error loading docs: {e}")
        return

    log(f"Indexing {len(docs)} API endpoints...")
    count = 0
    for doc in docs:
        text = f"Method: {doc.get('method')} Endpoint: {doc.get('endpoint')} Source: {doc.get('source')}"
        if store.add(text, metadata=doc):
            count += 1
    
    log(f"Successfully indexed {count} endpoints.")

if __name__ == "__main__":
    index_docs()
