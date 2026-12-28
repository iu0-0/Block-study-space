import pytest

from app.config import settings
from app.database import SessionLocal
from app.models import Chunk, UsageLog
from app.services import retrieval, sarvam_client


@pytest.mark.test_embed_unit
def test_embed_calls_token_factory_and_logs_usage(alice, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "data": [
                    {"index": 1, "embedding": [0.0, 1.0]},
                    {"index": 0, "embedding": [1.0, 0.0]},
                ],
                "usage": {"prompt_tokens": 500},
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setattr(sarvam_client.httpx, "post", fake_post)

    db = SessionLocal()
    try:
        user_id = 1
        vectors = sarvam_client.embed(db, user_id, ["first", "second"], kind="document")
        assert vectors == [[1.0, 0.0], [0.0, 1.0]]
        assert captured["url"] == "https://api.sarvam.ai/v2/embeddings"
        assert captured["json"]["model"] == "embeddinggemma-2"
        assert captured["json"]["input"] == ["title: none | text: first", "title: none | text: second"]

        logs = db.query(UsageLog).filter(UsageLog.service == "embeddings").all()
        assert len(logs) == 1
        assert logs[0].credits == round(500 * settings.rate_embed_per_million / 1e6, 4)
    finally:
        db.close()


@pytest.mark.test_embed_unit
def test_embed_uses_query_prefix(alice, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"index": 0, "embedding": [0.5, 0.5]}], "usage": {"prompt_tokens": 20}}

    monkeypatch.setattr(sarvam_client.httpx, "post", lambda url, headers=None, json=None, timeout=None: (captured.update(json=json) or FakeResponse()))

    db = SessionLocal()
    try:
        vectors = sarvam_client.embed(db, 1, ["what is sorting"], kind="query")
        assert vectors == [[0.5, 0.5]]
        assert captured["json"]["input"] == ["task: search result | query: what is sorting"]
    finally:
        db.close()


def test_hybrid_rrf_combines_semantic_and_keyword():
    chunks = [
        Chunk(page=1, text="Unrelated weather notes.", embedding=[0.0, 1.0]),
        Chunk(page=2, text="Divide and conquer sorting algorithm.", embedding=[0.99, 0.01]),
        Chunk(page=3, text="Graph traversal using a queue.", embedding=[0.1, 0.9]),
    ]
    result = retrieval.hybrid_rrf(chunks, "sorting", [1.0, 0.0], limit=1)
    assert [c.page for c in result] == [2]


def test_legacy_chunks_without_embeddings_use_keyword_search():
    chunks = [
        Chunk(page=i, text=f"Page {i} content " + ("x" * 3000), embedding=None)
        for i in range(1, 12)
    ]
    chunks[4].text = "Merge sort runs in n log n time. " + ("x" * 3000)

    class LegacyDoc:
        pass

    doc = LegacyDoc()
    doc.chunks = chunks
    result = retrieval.find(doc, "merge sort", limit=2)
    assert any(c.page == 5 for c in result)


def test_find_falls_back_to_keyword_when_query_embed_fails(monkeypatch):
    chunks = [
        Chunk(page=i, text=f"Page {i} content " + ("x" * 3000), embedding=[1.0, 0.0])
        for i in range(1, 12)
    ]
    chunks[2].text = "Breadth first search uses a queue. " + ("x" * 3000)

    class EmbeddedDoc:
        pass

    doc = EmbeddedDoc()
    doc.chunks = chunks

    def fail_embed(*args, **kwargs):
        raise sarvam_client.SarvamError("down")

    monkeypatch.setattr(sarvam_client, "embed", fail_embed)
    result = retrieval.find(doc, "breadth first search", limit=2, db=object(), user_id=1)
    assert any(c.page == 3 for c in result)
