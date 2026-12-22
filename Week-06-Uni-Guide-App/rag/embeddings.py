"""Step 5: turn text into vectors with the OpenAI SDK's embeddings endpoint."""
from __future__ import annotations

import numpy as np
import openai

import clients
import config


class EmbeddingError(RuntimeError):
    pass


def embed_texts(texts: list[str], batch_size: int = 64) -> np.ndarray:
    """Return an (n, dim) float32 array of L2-normalised vectors."""
    if not texts:
        return np.zeros((0, 0), dtype="float32")
    try:
        client = clients.embedding_client()
    except clients.ConfigError as e:
        raise EmbeddingError(str(e)) from e

    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        try:
            resp = client.embeddings.create(model=config.EMBEDDING_MODEL, input=batch)
        except openai.OpenAIError as e:  # the SDK already retried transient errors
            raise EmbeddingError(f"Embedding request failed {clients.describe_error(e)}") from e
        vectors.extend(d.embedding for d in sorted(resp.data, key=lambda d: d.index))

    arr = np.asarray(vectors, dtype="float32")
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return arr / norms  # normalised => dot product == cosine similarity
