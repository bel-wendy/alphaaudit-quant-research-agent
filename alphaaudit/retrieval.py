"""Recherche : BM25, embeddings, et fusion RRF écrite à la main."""
import hashlib

import numpy as np

from .bm25 import BM25
from .config import DATA_DIR, EMBED_MODEL, RRF_K, TOP_K


def rrf(rankings, k=RRF_K):
    """Reciprocal Rank Fusion : score(d) = somme sur les listes de 1 / (k + rang)."""
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)


class SentenceEmbedder:
    """Embeddings multilingues (questions en français, documents en anglais)."""

    def __init__(self, model_name=EMBED_MODEL):
        from sentence_transformers import SentenceTransformer
        self.name = model_name
        self.model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts):
        return np.asarray(self.model.encode(texts, normalize_embeddings=True, batch_size=32))


class DenseIndex:
    def __init__(self, texts, embedder):
        self.embedder = embedder
        key = hashlib.md5(("".join(texts) + embedder.name).encode()).hexdigest()[:10]
        cache = DATA_DIR / f"embeddings_{key}.npy"
        if cache.exists():
            self.vectors = np.load(cache)
        else:
            self.vectors = embedder.encode(texts)
            try:
                np.save(cache, self.vectors)
            except OSError:
                pass

    def search(self, query, k=TOP_K):
        q = self.embedder.encode([query])[0]
        sims = self.vectors @ q
        return list(np.argsort(-sims)[:k])


class Retriever:
    """mode = 'bm25', 'dense' ou 'hybrid' (BM25 + dense fusionnés par RRF)."""

    def __init__(self, passages, mode="hybrid", embedder=None, top_k=TOP_K):
        self.passages = passages
        self.mode = mode
        self.top_k = top_k
        texts = [p["text"] for p in passages]
        self.bm25 = BM25(texts)
        self.dense = None
        if mode in ("dense", "hybrid"):
            self.dense = DenseIndex(texts, embedder or SentenceEmbedder())

    def search(self, query, k=None):
        k = k or self.top_k
        depth = 4 * k  # on fusionne des listes plus longues que k
        if self.mode == "bm25":
            idx = self.bm25.search(query, k)
        elif self.mode == "dense":
            idx = self.dense.search(query, k)
        else:
            idx = rrf([self.bm25.search(query, depth), self.dense.search(query, depth)])[:k]
        return [self.passages[i] for i in idx]
