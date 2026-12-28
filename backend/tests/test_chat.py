from types import SimpleNamespace

import pytest

from app.config import settings
from app.database import SessionLocal
from app.models import Message, UsageLog, User
from app.routers import chat as chat_router
from app.services import sarvam_client


def _seed_messages(email: str, doc_id: int, pairs: list[tuple[str, str]]):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).one()
        for role, text in pairs:
            db.add(Message(user_id=user.id, document_id=doc_id, role=role, text=text, pages=[]))
        db.commit()
    finally:
        db.close()


def test_chat_sends_last_six_messages_in_order(alice, bob, document, monkeypatch):
    _seed_messages(
        "alice@example.com",
        document,
        [
            ("user", "Old Q1"),
            ("bot", "Old A1"),
            ("user", "Q2"),
            ("bot", "A2"),
            ("user", "Q3"),
            ("bot", "A3"),
            ("user", "Q4"),
            ("bot", "A4"),
        ],
    )
    db = SessionLocal()
    try:
        bob_user = db.query(User).filter(User.email == "bob@example.com").one()
        db.add(Message(user_id=bob_user.id, document_id=document, role="user", text="BOB SECRET", pages=[]))
        db.commit()
    finally:
        db.close()

    captured = {}

    def fake_chat(db, user_id, messages, **kwargs):
        captured["messages"] = messages
        return "Merge sort splits the list. [page 1]", []

    monkeypatch.setattr(sarvam_client, "chat", fake_chat)

    res = alice.post(f"/chat/{document}", json={"question": "Summarise merge sort"})
    assert res.status_code == 200
    assert res.json()["pages"] == [1]

    history_messages = captured["messages"][1:-1]
    assert [m["content"] for m in history_messages] == ["Q2", "A2", "Q3", "A3", "Q4", "A4"]
    assert [m["role"] for m in history_messages] == ["user", "assistant", "user", "assistant", "user", "assistant"]
    assert all("BOB SECRET" not in m["content"] for m in captured["messages"])


def test_short_followup_uses_previous_user_question_for_search(alice, document, monkeypatch):
    _seed_messages("alice@example.com", document, [("user", "What is merge sort?"), ("bot", "It sorts lists.")])
    queries = []

    def fake_find(doc, query, limit=8, **kwargs):
        queries.append(query)
        return doc.chunks

    def fake_chat(db, user_id, messages, **kwargs):
        return "Merge sort example. [page 1]", []

    monkeypatch.setattr(chat_router.retrieval, "find", fake_find)
    monkeypatch.setattr(sarvam_client, "chat", fake_chat)

    res = alice.post(f"/chat/{document}", json={"question": "Give an example"})
    assert res.status_code == 200
    assert queries == ["What is merge sort?"]

    queries.clear()
    _seed_messages("alice@example.com", document, [("user", "Explain merge sort"), ("bot", "It divides and merges.")])
    res2 = alice.post(f"/chat/{document}", json={"question": "Why does it split?"})
    assert res2.status_code == 200
    assert queries == ["Explain merge sort Why does it split?"]


def test_outside_knowledge_allowed_only_when_user_asks(alice, document, monkeypatch):
    def fake_chat_with_page(db, user_id, messages, **kwargs):
        return "Not from your PDF: Quick sort uses a pivot. [page 1]", []

    monkeypatch.setattr(sarvam_client, "chat", fake_chat_with_page)

    exact = "give something related to the topic which is not present in pdf"
    res = alice.post(f"/chat/{document}", json={"question": exact})
    assert res.status_code == 200
    data = res.json()
    assert data["text"] == "Not from your PDF: Quick sort uses a pivot."
    assert data["pages"] == []
    assert chat_router.UNVERIFIED not in data["text"]
    assert "[page 1]" not in data["text"]

    # When the model puts the outside-knowledge prefix WITHOUT page refs on a normal PDF-only question,
    # UNVERIFIED must STILL be appended because the student did not ask for outside knowledge.
    def fake_chat_unasked(db, user_id, messages, **kwargs):
        return "Not from your PDF: Quick sort uses a pivot.", []

    monkeypatch.setattr(sarvam_client, "chat", fake_chat_unasked)

    res_unasked = alice.post(f"/chat/{document}", json={"question": "What is merge sort?"})
    assert res_unasked.status_code == 200
    unasked_data = res_unasked.json()
    assert chat_router.UNVERIFIED in unasked_data["text"]


def test_outside_knowledge_mixed_answer_keeps_only_pdf_citations(alice, document, monkeypatch):
    def fake_chat(db, user_id, messages, **kwargs):
        return "Merge sort splits lists. [page 1]\n\nNot from your PDF: Timsort mixes merge and insertion sort. [page 2]", []

    monkeypatch.setattr(sarvam_client, "chat", fake_chat)

    res = alice.post(f"/chat/{document}", json={"question": "Explain merge sort and go beyond the PDF"})
    assert res.status_code == 200
    data = res.json()
    assert "[page 1]" in data["text"]
    assert "[page 2]" not in data["text"]
    assert data["pages"] == [1]
    assert chat_router.UNVERIFIED not in data["text"]


def test_not_covered_uses_fixed_translation_without_translate_call(alice, document, monkeypatch):
    translate_called = False

    def fake_translate(*args, **kwargs):
        nonlocal translate_called
        translate_called = True
        raise AssertionError("sarvam_client.translate should not be called for NOT_COVERED")

    def fake_chat(db, user_id, messages, **kwargs):
        return chat_router.NOT_COVERED, []

    monkeypatch.setattr(sarvam_client, "translate", fake_translate)
    monkeypatch.setattr(sarvam_client, "chat", fake_chat)

    for lang in ("en-IN", "hi-IN", "ta-IN"):
        res = alice.post(f"/chat/{document}", json={"question": "What is photosynthesis?", "language": lang})
        assert res.status_code == 200
        data = res.json()
        assert data["text"] == chat_router.NOT_COVERED_TEXT[lang]
        assert data["pages"] == []
        assert chat_router.UNVERIFIED not in data["text"]

    assert translate_called is False


@pytest.mark.test_prism_unit
def test_prism_classify_message_logs_usage(alice, monkeypatch):
    captured = {}

    class FakeDecisions:
        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                answers={"route": SimpleNamespace(choice="task_todo", confidence=0.92)},
                usage=SimpleNamespace(input_tokens=250),
            )

    monkeypatch.setattr(sarvam_client, "client", lambda: SimpleNamespace(decisions=FakeDecisions()))
    db = SessionLocal()
    try:
        route, conf = sarvam_client.classify_message(db, 1, "add task revise graphs", has_history=False)
        assert route == "task_todo"
        assert conf == 0.92
        assert captured["model"] == "sarvam-prism"
        assert captured["questions"]["route"]["type"] == "choice"
        logs = db.query(UsageLog).filter(UsageLog.service == "prism").all()
        assert len(logs) == 1
        assert logs[0].credits == round(250 * settings.rate_prism_per_million / 1e6, 4)
    finally:
        db.close()


def test_prism_unsure_never_allows_outside_knowledge(alice, document, monkeypatch):
    monkeypatch.setattr(sarvam_client, "classify_message", lambda *args, **kwargs: ("outside_pdf", 0.50))
    monkeypatch.setattr(sarvam_client, "chat", lambda *args, **kwargs: ("Not from your PDF: extra info.", []))

    # Even when Prism leans outside_pdf with low confidence, it falls back safely.
    # For a normal question, UNVERIFIED is still appended.
    res = alice.post(f"/chat/{document}", json={"question": "What is merge sort?"})
    assert res.status_code == 200
    assert chat_router.UNVERIFIED in res.json()["text"]


def test_prism_confident_pdf_question_blocks_outside_knowledge(alice, document, monkeypatch):
    monkeypatch.setattr(sarvam_client, "classify_message", lambda *args, **kwargs: ("pdf_question", 0.95))
    monkeypatch.setattr(sarvam_client, "chat", lambda *args, **kwargs: ("Not from your PDF: extra info.", []))

    res = alice.post(
        f"/chat/{document}",
        json={"question": "give something related to the topic which is not present in pdf"},
    )
    assert res.status_code == 200
    assert chat_router.UNVERIFIED in res.json()["text"]


def test_prism_confident_task_narrows_tools(alice, document, monkeypatch):
    captured = {}

    def fake_chat(db, user_id, messages, tools=None, **kwargs):
        captured["tools"] = tools
        return "Done.", [("add_todo", {"title": "Revise graphs"})]

    monkeypatch.setattr(sarvam_client, "classify_message", lambda *args, **kwargs: ("task_todo", 0.96))
    monkeypatch.setattr(sarvam_client, "chat", fake_chat)

    res = alice.post(f"/chat/{document}", json={"question": "add task revise graphs"})
    assert res.status_code == 200
    assert [t["function"]["name"] for t in captured["tools"]] == ["add_todo"]
    assert res.json()["actions"] == [{"name": "add_todo", "value": "Revise graphs"}]


def test_prism_error_falls_back_to_existing_behavior(alice, document, monkeypatch):
    def boom(*args, **kwargs):
        raise sarvam_client.SarvamError("prism down")

    monkeypatch.setattr(sarvam_client, "classify_message", boom)
    monkeypatch.setattr(sarvam_client, "chat", lambda *args, **kwargs: ("Not from your PDF: Quick sort uses a pivot.", []))

    exact = "give something related to the topic which is not present in pdf"
    res = alice.post(f"/chat/{document}", json={"question": exact})
    assert res.status_code == 200
    assert chat_router.UNVERIFIED not in res.json()["text"]

