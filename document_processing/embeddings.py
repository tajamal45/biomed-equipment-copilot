"""Embeddings: optional local Sentence-Transformers, else lightweight BM25 index.

The default deployment intentionally avoids multi-hundred-MB model downloads so it
runs reliably on Streamlit Community Cloud. If `sentence-transformers` is installed
and USE_SENTENCE_TRANSFORMERS=1, dense embeddings are used for ranking instead.
Either way, chunks are ALWAYS pre-filtered to the exact manufacturer + model.
"""
from __future__ import annotations
import math, os, re
from collections import Counter

STOP = set("the a an and or of to in for on with is are be this that it as at by from".split())


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9][a-z0-9\-]*", (text or "").lower())
            if t not in STOP and len(t) > 1]


class BM25Index:
    """Small, dependency-free BM25 over an in-memory chunk list."""
    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [tokenize(d) for d in documents]
        self.N = len(self.docs)
        self.avgdl = (sum(len(d) for d in self.docs) / self.N) if self.N else 0
        df: Counter = Counter()
        for d in self.docs:
            df.update(set(d))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def scores(self, query: str) -> list[float]:
        q = tokenize(query)
        out = []
        for i, tf in enumerate(self.tf):
            dl = len(self.docs[i]) or 1
            s = 0.0
            for t in q:
                if t in tf:
                    denom = tf[t] + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
                    s += self.idf.get(t, 0.0) * tf[t] * (self.k1 + 1) / denom
            out.append(s)
        return out


def dense_rank(query: str, documents: list[str]) -> list[float] | None:
    if os.getenv("USE_SENTENCE_TRANSFORMERS") != "1":
        return None
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
        emb = model.encode([query] + documents, normalize_embeddings=True)
        return [float(emb[0] @ e) for e in emb[1:]]
    except Exception:
        return None
