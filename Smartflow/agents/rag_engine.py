# agents/rag_engine.py
# RAG (Retrieval-Augmented Generation) Engine
# Provides semantic search using Ollama embeddings + local vector store

from datetime import datetime
from core.logger import log
from memory.vector_store import store
from services.llm_service import get_embeddings as get_embedding

# ==========================================
# CONFIG
# ==========================================

# ==========================================
# DOCUMENT INGESTION
# ==========================================

def add_document(text, source="unknown", doc_type="general", metadata=None, relevance_confirmed=False):
    """
    Add a document to the RAG index.
    Text is chunked and each chunk gets an embedding.
    """
    if not text or not text.strip():
        return 0

    chunks = chunk_text(text, chunk_size=500, overlap=50)
    added = 0

    for i, chunk in enumerate(chunks):
        meta = metadata or {}
        meta.update({
            "source": source,
            "type": doc_type,
            "chunk_index": i
        })
        
        if store.add(chunk, metadata=meta, relevance_confirmed=relevance_confirmed):
            added += 1

    log(f"RAG: Indexed {added} chunks from '{source}' using unified VectorStore.")
    return added


def add_file(file_path, doc_type="file"):
    """Index an entire file."""
    if not os.path.exists(file_path):
        log(f"RAG: File not found: {file_path}")
        return 0

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception as e:
        log(f"RAG: Read error: {e}")
        return 0

    # System-level indexing (local files) is auto-confirmed as relevant
    return add_document(content, source=file_path, doc_type=doc_type, relevance_confirmed=True)


def add_directory(dir_path, extensions=None, doc_type="codebase"):
    """Index all matching files in a directory."""
    if extensions is None:
        extensions = [".py", ".md", ".json", ".txt", ".html"]

    total = 0
    for root, _, files in os.walk(dir_path):
        # Skip __pycache__, .git, node_modules
        if any(skip in root for skip in ["__pycache__", ".git", "node_modules", ".env"]):
            continue
        for fname in files:
            if any(fname.endswith(ext) for ext in extensions):
                fpath = os.path.join(root, fname)
                total += add_file(fpath, doc_type=doc_type)

    log(f"RAG: Indexed {total} chunks from directory '{dir_path}'")
    return total


# ==========================================
# RETRIEVAL
# ==========================================

def search(query, top_k=5, doc_type=None, min_score=0.3):
    """
    Semantic search over the unified vector store.
    """
    results = store.search(query, top_n=top_k * 2) # Get more to filter by type
    
    filtered = []
    for r in results:
        if r["score"] < min_score:
            continue
        
        # Filter by doc_type if requested
        if doc_type and r.get("metadata", {}).get("type") != doc_type:
            continue
            
        filtered.append({
            "text": r["text"],
            "source": r.get("metadata", {}).get("source", "unknown"),
            "type": r.get("metadata", {}).get("type", "unknown"),
            "score": round(r["score"], 4),
            "metadata": r.get("metadata", {})
        })
        
    return filtered[:top_k]


def build_context(query, top_k=5, doc_type=None):
    """
    Build a retrieval-augmented context string for LLM prompting.
    This is the main RAG interface for other agents.
    """
    results = search(query, top_k=top_k, doc_type=doc_type)

    if not results:
        return "", []

    context_parts = []
    for i, r in enumerate(results, 1):
        context_parts.append(
            f"[Source {i}: {r['source']} (relevance: {r['score']})]\n{r['text']}"
        )

    context = "\n\n---\n\n".join(context_parts)
    return context, results


# ==========================================
# TEXT CHUNKING
# ==========================================

def chunk_text(text, chunk_size=500, overlap=50):
    """
    Split text into overlapping chunks for embedding.
    Tries to split on paragraph/sentence boundaries.
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    # Split by paragraphs first
    paragraphs = text.split("\n\n")
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) <= chunk_size:
            current_chunk += para + "\n\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            # If single paragraph is too long, split by sentences
            if len(para) > chunk_size:
                sentences = para.replace(". ", ".\n").split("\n")
                current_chunk = ""
                for sent in sentences:
                    if len(current_chunk) + len(sent) <= chunk_size:
                        current_chunk += sent + " "
                    else:
                        if current_chunk.strip():
                            chunks.append(current_chunk.strip())
                        current_chunk = sent + " "
            else:
                current_chunk = para + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


# ==========================================
# INDEX MANAGEMENT
# ==========================================

def get_index_stats():
    """Get statistics about the current index."""
    docs = store.data
    
    sources = set()
    types = {}
    for d in docs:
        meta = d.get("metadata", {})
        sources.add(meta.get("source", "unknown"))
        typ = meta.get("type", "unknown")
        types[typ] = types.get(typ, 0) + 1

    return {
        "total_chunks": len(docs),
        "sources": len(sources),
        "types": types,
        "metadata": {"rebuilt_at": datetime.now().isoformat()},
    }


def clear_index():
    """Clear the entire vector index."""
    with store.lock:
        store.data = []
        store.hashes = set()
        store.vectors = None
        store._needs_save = True
    log("RAG: Unified index cleared.")
