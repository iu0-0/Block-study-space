import math
import re
from collections import Counter

from ..models import Chunk, Document


def spread(chunks: list[Chunk], limit: int) -> list[Chunk]:
    """Evenly spaced passages from the whole document."""
    if len(chunks) <= limit:
        return chunks
    if limit <= 1:
        return chunks[:1]
    indexes = {int(i * (len(chunks) - 1) / (limit - 1)) for i in range(limit)}
    return [chunks[i] for i in sorted(indexes)]


# Common words that would otherwise make unrelated passages look relevant
STOPWORDS = set("""a about an and are as at be by can could define describe do does explain for from give how i in is it
me of on or please tell that the this to was what when where which who why will with would you""".split())

# Generic study-request words stripped from queries so suggestion chips like
# "Give an example" or "Explain this simply" fall back to conversation topic or spread().
GENERIC_QUERY_TERMS = set("""asked better concept detail document example important key might more
note overview pdf point simple simply summarise summarie summarize summary topic viva""".split())


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    # drop common words, and treat "trees" and "tree" as the same word
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in STOPWORDS]


def topic_tokens(text: str) -> list[str]:
    return [term for term in _tokens(text) if term not in GENERIC_QUERY_TERMS]


def bm25(chunks: list[Chunk], question: str, limit: int = 12) -> list[Chunk]:
    query = topic_tokens(question)
    if not query:
        return spread(chunks, limit)

    document_terms = [_tokens(c.text) for c in chunks]
    average_length = sum(map(len, document_terms)) / max(len(document_terms), 1)
    document_frequency = Counter(term for terms in document_terms for term in set(terms))
    query_terms = set(query)
    scored = []

    for index, terms in enumerate(document_terms):
        frequencies = Counter(terms)
        length = len(terms)
        score = 0.0
        for term in query_terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            idf = math.log(1 + (len(chunks) - document_frequency[term] + 0.5) /
                           (document_frequency[term] + 0.5))
            denominator = frequency + 1.2 * (1 - 0.75 + 0.75 * length / max(average_length, 1))
            score += idf * (frequency * 2.2) / denominator
        if score > 0:
            scored.append((score, index))

    if not scored:
        return spread(chunks, limit)

    scored.sort(key=lambda item: (-item[0], item[1]))
    indexes = {index for _score, index in scored[:limit]}
    return [chunks[index] for index in sorted(indexes)]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def vector_rank(chunks: list[Chunk], query_vector: list[float], limit: int = 12) -> list[int]:
    """Return chunk indexes ordered by cosine similarity (dot product for unit-length vectors)."""
    scored = []
    for index, chunk in enumerate(chunks):
        emb = getattr(chunk, "embedding", None)
        if not emb or len(emb) != len(query_vector):
            continue
        scored.append((_dot(query_vector, emb), index))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [index for _score, index in scored[:limit]]


def hybrid_rrf(chunks: list[Chunk], question: str, query_vector: list[float] | None, limit: int = 8) -> list[Chunk]:
    """Combine BM25 keyword rank with semantic vector rank via Reciprocal Rank Fusion."""
    keyword_chunks = bm25(chunks, question, limit=max(limit * 2, 12))
    if not query_vector:
        return keyword_chunks[:limit]
    chunk_index = {id(chunk): i for i, chunk in enumerate(chunks)}
    kw_order = [chunk_index[id(chunk)] for chunk in keyword_chunks]
    vec_order = vector_rank(chunks, query_vector, limit=max(limit * 2, 12))
    if not vec_order:
        return keyword_chunks[:limit]
    k = 60
    scores: dict[int, float] = {}
    for rank, idx in enumerate(kw_order):
        scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    for rank, idx in enumerate(vec_order):
        scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    top_indexes = sorted(scores, key=lambda idx: (-scores[idx], idx))[:limit]
    return [chunks[idx] for idx in sorted(top_indexes)]


def find(doc: Document, question: str, limit: int = 8, *, db=None, user_id: int | None = None) -> list[Chunk]:
    total_characters = sum(len(chunk.text) for chunk in doc.chunks)
    if total_characters < 24000:
        return doc.chunks
    has_embeddings = any(getattr(chunk, "embedding", None) for chunk in doc.chunks)
    query_vector = None
    if has_embeddings and db is not None and user_id is not None and question.strip():
        from . import sarvam_client
        try:
            vectors = sarvam_client.embed(db, user_id, [question], kind="query")
            if vectors:
                query_vector = vectors[0]
        except Exception:
            query_vector = None  # gracefully fall back to keyword search
    if query_vector is not None:
        return hybrid_rrf(doc.chunks, question, query_vector, limit)
    return bm25(doc.chunks, question, limit)


def as_context(chunks: list[Chunk]) -> str:
    return "\n\n".join(f"[page {c.page}]\n{c.text}" for c in chunks)