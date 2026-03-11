import threading
import time
import hashlib
import os
import json
import numpy as np
from datetime import datetime
from services.llm_service import get_embeddings
from core.logger import log

class VectorStore:
    MAX_ENTRIES = 500  # Memory cap — evict oldest when exceeded
    RELEVANCE_THRESHOLD = 0.3  # Minimum score for RAG injection

    def __init__(self, collection_name="default"):
        self.collection_name = collection_name
        self.storage_dir = os.path.join("data", "vector_store")
        self.storage_path = os.path.join(self.storage_dir, f"{collection_name}.json")
        self.data = []
        self.vectors = None 
        self.hashes = set() # For deduplication
        
        self.lock = threading.Lock()
        self.file_lock = threading.Lock()
        self._needs_save = False
        
        os.makedirs(self.storage_dir, exist_ok=True)
        self._load()
        
        # Start background indexer/saver
        self._is_running = True
        threading.Thread(target=self._maintenance_loop, daemon=True).start()

    def _maintenance_loop(self):
        """Background thread to periodically save data and optimize index."""
        while self._is_running:
            try:
                if self._needs_save:
                    self._save()
                time.sleep(10) # Save every 10s if changed
            except Exception as e:
                log(f"VectorStore maintenance error: {e}")
                time.sleep(30)

    def _load(self):
        """Load data from disk and populate hashes."""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                
                # Rebuild hashes for fast dupe check
                self.hashes = {hashlib.md5(item["text"].encode()).hexdigest() for item in self.data}
                self._rebuild_cache()
                log(f"✅ VectorStore '{self.collection_name}' loaded: {len(self.data)} entries")
            except Exception as e:
                log(f"⚠️ Failed to load vector store: {e}")
                self.data = []
        else:
            self.data = []

    def _rebuild_cache(self):
        """Build a numpy matrix of all vectors for fast search."""
        with self.lock:
            if self.data:
                try:
                    self.vectors = np.array([item["vector"] for item in self.data])
                except Exception as e:
                    log(f"⚠️ Error building numpy matrix: {e}")
                    self.vectors = None
            else:
                self.vectors = None

    def _save(self):
        """Save storage to disk atomically."""
        with self.file_lock:
            try:
                # Snapshot data while holding lock
                with self.lock:
                    snapshot = list(self.data)
                    self._needs_save = False

                temp_file = self.storage_path + ".tmp"
                with open(temp_file, "w", encoding="utf-8") as f:
                    json.dump(snapshot, f)
                
                if os.path.exists(self.storage_path):
                    os.remove(self.storage_path)
                os.rename(temp_file, self.storage_path)
            except Exception as e:
                log(f"⚠️ Failed to save vector store: {e}")
                self._needs_save = True # Try again later

    def add(self, text, metadata=None, relevance_confirmed=False):
        """
        Add a new entry with deduplication and Phase 5 Hardening.
        
        🛡️ Rule 3 Enforcement:
        - Must be > 1500 characters for general docs.
        - Must have relevance_confirmed=True for web content.
        """
        if not text or not text.strip():
            return False
            
        # Skip strict checks for metadata-marked 'system' or 'memory_lesson' types
        doc_type = (metadata or {}).get("type", "general")
        if doc_type not in ["system", "memory_lesson"]:
            if len(text) < 1500:
                log(f"🛡️ RAG REJECTED: Content too short ({len(text)} chars). Min: 1500.")
                return False
            if not relevance_confirmed:
                log(f"🛡️ RAG REJECTED: Relevance not confirmed by agent.")
                return False

        txt_hash = hashlib.md5(text.encode()).hexdigest()
        
        with self.lock:
            if txt_hash in self.hashes:
                return False # Already exists
            
        vector = get_embeddings(text)
        if vector:
            with self.lock:
                self.data.append({
                    "text": text,
                    "vector": vector,
                    "metadata": metadata or {},
                    "timestamp": datetime.now().isoformat()
                })
                self.hashes.add(txt_hash)
                self._needs_save = True

            # Evict oldest entries if over cap
            with self.lock:
                if len(self.data) > self.MAX_ENTRIES:
                    evict_count = len(self.data) - self.MAX_ENTRIES
                    self.data = self.data[evict_count:]
                    self.hashes = {hashlib.md5(item["text"].encode()).hexdigest() for item in self.data}
                    log(f"🧹 VectorStore: Evicted {evict_count} oldest entries (cap: {self.MAX_ENTRIES})")
                
            # Rebuild index periodically
            if len(self.data) == 1 or len(self.data) % 5 == 0:
                self._rebuild_cache()
            return True
        return False

    def search(self, query, top_n=3):
        """Vectorized search using cosine similarity."""
        query_vector = get_embeddings(query)
        
        if not query_vector:
            return []
            
        if self.vectors is None:
            if self.data:
                self._rebuild_cache()
            else:
                return []
        
        # Ensure query_vector is numpy
        query_vector = np.array(query_vector)

        # Vectorized cosine similarity
        # (Vectors are assumed to be normalized or we handle it here)
        q_norm = np.linalg.norm(query_vector)
        if q_norm == 0: return []
        
        # Calculate norms for all storage vectors at once
        v_norms = np.linalg.norm(self.vectors, axis=1)
        v_norms[v_norms == 0] = 1 # Avoid division by zero
        
        # Dot products
        dots = np.dot(self.vectors, query_vector)
        
        # Similarities
        similarities = dots / (v_norms * q_norm)

        results = []
        for i, score in enumerate(similarities):
            results.append({
                "text": self.data[i]["text"],
                "metadata": self.data[i]["metadata"],
                "score": float(score)
            })

        # Sort by score descending and filter by relevance threshold
        results.sort(key=lambda x: x["score"], reverse=True)
        filtered = [r for r in results[:top_n] if r["score"] >= self.RELEVANCE_THRESHOLD]
        return filtered

store = VectorStore("engineering_memory")
