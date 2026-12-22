"""Step 5: turn text into vectors using a plain HTTP call to an
OpenAI-compatible /embeddings endpoint (works with OpenAI, Ollama, etc.)."""
from __future__ import annotations

import time

import numpy as np
import requests

import config


class EmbeddingError(RuntimeError):
    pass


def _post_with_retry(headers: dict, payload: dict, max_retries: int = 5) -> requests.Response:
    """POST to /embeddings. Retries genuine rate limits (429) with backoff; fails fast on
    'insufficient_quota' (billing) and shows the provider's real error message."""
    url = f"{config.EMBEDDING_BASE_URL}/embeddings"
    for attempt in range(max_retries + 1):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
        except requests.RequestException as e:
            raise EmbeddingError(f"Embedding request failed: {e}") from e
        if resp.status_code == 429 and "insufficient_quota" not in resp.text and attempt < max_retries:
            try:
                wait = float(resp.headers.get("Retry-After", ""))
            except ValueError:
                wait = 2 ** attempt  # 1, 2, 4, 8, 16 s
            time.sleep(min(wait, 30))
            continue
        if resp.status_code >= 400:
            hint = ""
            if "insufficient_quota" in resp.text:
                hint = " -> Your OpenAI account has no available credit. Add billing/credits at platform.openai.com."
            raise EmbeddingError(f"Embedding request failed ({resp.status_code}): {resp.text[:300]}{hint}")
        return resp
    raise EmbeddingError("Embedding request failed: too many retries.")


def embed_texts(texts: list[str], batch_size: int = 64) -> np.ndarray:
    """Return an (n, dim) float32 array of L2-normalised vectors."""
    if not texts:
        return np.zeros((0, 0), dtype="float32")
    headers = {"Content-Type": "application/json"}
    if config.EMBEDDING_API_KEY:
        headers["Authorization"] = f"Bearer {config.EMBEDDING_API_KEY}"

    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = _post_with_retry(headers, {"model": config.EMBEDDING_MODEL, "input": batch})
        data = sorted(resp.json()["data"], key=lambda d: d["index"])
        vectors.extend(d["embedding"] for d in data)

    arr = np.asarray(vectors, dtype="float32")
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return arr / norms  # normalised => dot product == cosine similarity
