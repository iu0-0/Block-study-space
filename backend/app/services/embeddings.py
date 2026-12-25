"""Turns text into vectors. Runs on your own machine, so it costs no credits."""
import hashlib
import re
from functools import lru_cache
from threading import Lock

import numpy as np

from ..config import settings

_model_lock = Lock()


@lru_cache
def _model():
    from sentence_transformers import SentenceTransformer  # slow import, so done lazily
    with _model_lock:
        return SentenceTransformer(settings.embedding_model)


def warm() -> None:
    """Load the local embedding model before the first PDF upload."""
    if settings.embedding_model != "hash":
        _model()


def embed(texts: list[str], *, query: bool = False) -> list[list[float]]:
    if settings.embedding_model == "hash":  # word-count stand-in for tests
        out = []
        for text in texts:
            v = np.zeros(256)
            for word in re.findall(r"\w+", text.lower()):
                v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
            out.append((v / (np.linalg.norm(v) or 1)).tolist())
        return out
    if "e5" in settings.embedding_model:  # e5 models expect these prefixes
        texts = [("query: " if query else "passage: ") + t for t in texts]
    return _model().encode(texts, normalize_embeddings=True).tolist()
