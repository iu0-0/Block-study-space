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


def find(doc: Document, question: str, limit: int = 8) -> list[Chunk]:
    total_characters = sum(len(chunk.text) for chunk in doc.chunks)
    if total_characters < 24000:
        return doc.chunks
    return bm25(doc.chunks, question, limit)


def as_context(chunks: list[Chunk]) -> str:
    return "\n\n".join(f"[page {c.page}]\n{c.text}" for c in chunks)