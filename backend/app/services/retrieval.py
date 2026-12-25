import re

import numpy as np

from ..models import Chunk, Document
from . import embeddings

WHOLE_DOCUMENT = re.compile(r"summar|key points|overview|main (ideas|topics)|viva", re.I)


def spread(chunks: list[Chunk], limit: int) -> list[Chunk]:
    """Evenly spaced passages from the whole document."""
    if len(chunks) <= limit:
        return chunks
    return [chunks[int(i)] for i in np.linspace(0, len(chunks) - 1, limit)]


def find(doc: Document, question: str, limit: int = 6) -> list[Chunk]:
    if WHOLE_DOCUMENT.search(question):
        return spread(doc.chunks, 10)
    q = np.array(embeddings.embed([question], query=True)[0])
    scores = np.array([c.embedding for c in doc.chunks]) @ q
    best = np.argsort(scores)[::-1][:limit]
    return [doc.chunks[i] for i in sorted(best)]


def as_context(chunks: list[Chunk]) -> str:
    return "\n\n".join(f"[page {c.page}]\n{c.text}" for c in chunks)
