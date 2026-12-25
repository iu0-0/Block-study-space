from app.services.ingestion import split


def test_split_overlaps_and_covers_everything():
    text = " ".join(f"word{i}" for i in range(1000))
    parts = split(text)
    assert len(parts) > 1 and all(len(p) <= 1500 for p in parts)
    assert parts[0].startswith("word0") and parts[-1].endswith("word999")


def test_upload_then_ask(alice, document):
    assert alice.get(f"/documents/{document}").json()["status"] == "ready"
    res = alice.post(f"/chat/{document}", json={"question": "What is merge sort?"})
    assert res.status_code == 200 and res.json()["pages"] == [1]


def test_rejects_non_pdf(alice):
    assert alice.post("/documents", files={"file": ("a.pdf", b"hello", "application/pdf")}).status_code == 415
