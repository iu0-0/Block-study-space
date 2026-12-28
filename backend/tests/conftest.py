"""Tests use a temporary database and fake Sarvam, so they never cost credits."""
import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{tmp}/test.db",
                  UPLOAD_DIR=f"{tmp}/uploads", JWT_SECRET="test-secret-that-is-long-enough-for-hs256",
                  SARVAM_API_KEY="")

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.services import sarvam_client


@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def mock_sarvam(monkeypatch, request):
    """Ensure tests never call live Sarvam APIs or spend credits."""
    def fake_chat(db, user_id, messages, *, tools=None, schema=None, max_tokens=1200):
        if schema is not None:
            name = schema.__name__
            if name == "QuizOutput":
                return (
                    '{"questions": [{"question": "What does merge sort do?", '
                    '"options": ["Splits and merges", "Uses a queue", "Sorts randomly", "Nothing"], '
                    '"answer": 0, "explanation": "Merge sort splits the list and merges it."}]}',
                    [],
                )
            if name == "CardsOutput":
                return (
                    '{"cards": [{"front": "What is merge sort?", '
                    '"back": "An algorithm that splits and merges lists in n log n time."}]}',
                    [],
                )
        return "Merge sort splits the list and merges it in n log n time. [page 1]", []

    monkeypatch.setattr(sarvam_client, "chat", fake_chat)
    if not request.node.get_closest_marker("test_prism_unit"):
        monkeypatch.setattr(sarvam_client, "classify_message", lambda *args, **kwargs: (None, 0.0))
    if not request.node.get_closest_marker("test_embed_unit"):
        monkeypatch.setattr(sarvam_client, "embed", lambda db, user_id, texts, **kwargs: [])


def signed_in(email):
    client = TestClient(app)
    assert client.post("/auth/register", json={"email": email, "password": "password123"}).status_code == 201
    return client


@pytest.fixture
def alice():
    return signed_in("alice@example.com")


@pytest.fixture
def bob():
    return signed_in("bob@example.com")


def make_pdf(*pages):
    pdf = fitz.open()
    for text in pages:
        pdf.new_page().insert_text((50, 72), text)
    return pdf.tobytes()


@pytest.fixture
def document(alice):
    data = make_pdf("Merge sort splits the list and merges it in n log n time.",
                    "Breadth first search visits a graph level by level using a queue.")
    res = alice.post("/documents", files={"file": ("notes.pdf", data, "application/pdf")})
    assert res.status_code == 202
    return res.json()["id"]
