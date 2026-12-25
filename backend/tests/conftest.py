"""Tests use a temporary database and fake Sarvam, so they never cost credits."""
import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ.update(SARVAM_FAKE="true", EMBEDDING_MODEL="hash", DATABASE_URL=f"sqlite:///{tmp}/test.db",
                  UPLOAD_DIR=f"{tmp}/uploads", JWT_SECRET="test-secret-that-is-long-enough-for-hs256")

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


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
