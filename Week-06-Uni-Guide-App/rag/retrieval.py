"""Steps 6-7: store vectors + metadata, and retrieve by cosine similarity."""
from __future__ import annotations

import json
import os

import numpy as np

from .embeddings import embed_texts


class VectorStore:
    def __init__(self, vectors: np.ndarray | None = None, chunks: list[dict] | None = None):
        self.vectors = vectors if vectors is not None else np.zeros((0, 0), dtype="float32")
        self.chunks = chunks or []

    # ---- building / persistence -------------------------------------------------
    @classmethod
    def build(cls, chunks: list[dict]) -> "VectorStore":
        vectors = embed_texts([c["text"] for c in chunks])
        return cls(vectors, chunks)

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.save(path + ".npy", self.vectors)
        with open(path + ".json", "w", encoding="utf-8") as f:
            json.dump(self.chunks, f, ensure_ascii=False, indent=1)

    @classmethod
    def load(cls, path: str) -> "VectorStore | None":
        if not (os.path.exists(path + ".npy") and os.path.exists(path + ".json")):
            return None
        vectors = np.load(path + ".npy")
        with open(path + ".json", encoding="utf-8") as f:
            chunks = json.load(f)
        return cls(vectors, chunks)

    def __len__(self) -> int:
        return len(self.chunks)

    # ---- retrieval --------------------------------------------------------------
    def search(self, query: str, top_k: int = 4, min_score: float = 0.0) -> list[dict]:
        if not self.chunks:
            return []
        q = embed_texts([query])[0]
        scores = self.vectors @ q  # cosine similarity (vectors are normalised)
        order = np.argsort(-scores)[:top_k]
        results = []
        for idx in order:
            score = float(scores[idx])
            if score < min_score:
                continue
            results.append({**self.chunks[int(idx)], "score": round(score, 4)})
        return results
