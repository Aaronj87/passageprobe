"""Chunk indexing and the three retrieval strategies.

Strategies:
- bm25:     Okapi BM25 over chunk tokens (see bm25.py).
- semantic: cosine similarity over embedder vectors (default embedder is
            the built-in local lexical HashingEmbedder).
- hybrid:   weighted fusion of min-max normalized BM25 and clipped cosine:
            score = w_bm25 * bm25_norm + w_sem * max(cosine, 0).

Vectors are computed at index build time and kept in memory; the index is
rebuilt whenever the chunk configuration changes. Corpora for this tool are
developer-scale, so an exact in-memory scan is used instead of an ANN
library (see METHODOLOGY.md for the adapter point).
"""
import time

from .bm25 import BM25Index
from .chunking import chunk_text
from .store import config_key
from .text import tokenize
from .embedders import cosine

STRATEGIES = ("bm25", "semantic", "hybrid")
DEFAULT_HYBRID_WEIGHTS = (0.5, 0.5)


class RetrievalIndex:
    def __init__(self, store, embedder):
        self.store = store
        self.embedder = embedder
        self._cache_key = None
        self._chunks = []
        self._bm25 = None
        self._vectors = []

    def ensure_chunks(self, chunk_size, overlap):
        """Chunk every document under this configuration if not already done."""
        cfg = config_key(chunk_size, overlap)
        for doc in self.store.list_documents():
            existing = self.store.get_chunks(cfg, doc_id=doc["id"])
            if not existing:
                full = self.store.get_document(doc["id"])
                chunks = chunk_text(full["text"], chunk_size, overlap)
                self.store.replace_chunks(cfg, doc["id"], chunks)
        return cfg

    def build(self, chunk_size, overlap):
        cfg = self.ensure_chunks(chunk_size, overlap)
        if self._cache_key == cfg and self._chunks:
            return cfg
        self._chunks = self.store.get_chunks(cfg)
        self._bm25 = BM25Index([tokenize(c["text"]) for c in self._chunks])
        self._vectors = [self.embedder.embed(c["text"]) for c in self._chunks]
        self._cache_key = cfg
        return cfg

    @property
    def chunks(self):
        return self._chunks

    def search(self, query, strategy="hybrid", k=5, hybrid_weights=DEFAULT_HYBRID_WEIGHTS):
        """Return (results, latency_ms). results is the FULL ranking as a list
        of dicts {chunk_id, document_id, document_name, idx, text, score,
        bm25, cosine, rank} sorted by score desc. The full ranking (not just
        top-k) is returned so the Failure Investigator can prove a relevant
        chunk was ranked below k."""
        if strategy not in STRATEGIES:
            raise ValueError(f"Unknown strategy: {strategy}")
        started = time.perf_counter()
        bm25_scores = self._bm25.score(query) if self._bm25 else []
        query_vec = self.embedder.embed(query)
        cos_scores = [cosine(query_vec, v) for v in self._vectors]
        if strategy == "bm25":
            combined = list(bm25_scores)
        elif strategy == "semantic":
            combined = list(cos_scores)
        else:
            w_b, w_s = hybrid_weights
            top = max(bm25_scores) if bm25_scores else 0.0
            norm = [(s / top if top > 0 else 0.0) for s in bm25_scores]
            combined = [
                w_b * nb + w_s * max(cs, 0.0) for nb, cs in zip(norm, cos_scores)
            ]
        latency_ms = (time.perf_counter() - started) * 1000.0
        order = sorted(range(len(self._chunks)), key=lambda i: -combined[i])
        results = []
        for rank, i in enumerate(order, start=1):
            chunk = self._chunks[i]
            results.append(
                {
                    "chunk_id": chunk["id"],
                    "document_id": chunk["document_id"],
                    "document_name": chunk["document_name"],
                    "idx": chunk["idx"],
                    "text": chunk["text"],
                    "score": round(float(combined[i]), 6),
                    "bm25": round(float(bm25_scores[i]), 6) if bm25_scores else 0.0,
                    "cosine": round(float(cos_scores[i]), 6),
                    "rank": rank,
                }
            )
        return results, latency_ms
