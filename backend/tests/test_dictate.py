from types import SimpleNamespace

from app.config import settings
from app.database import SessionLocal
from app.models import UsageLog
from app.routers import voice as voice_router
from app.services import sarvam_client


def _fake_client(captured, text="Cleaned note.", transcript="um cleaned note"):
    class FakeDictate:
        def transcribe(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text=text, transcript=transcript)

    return SimpleNamespace(dictate=FakeDictate())


def test_dictate_requires_auth(alice):
    alice.post("/auth/logout")
    res = alice.post("/voice/dictate", files={"file": ("note.webm", b"audio", "audio/webm")})
    assert res.status_code == 401


def test_dictate_returns_clean_text_and_records_usage(alice, monkeypatch):
    captured = {}
    monkeypatch.setattr(sarvam_client, "client", lambda: _fake_client(captured))

    res = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"fake-audio", "audio/webm;codecs=opus")},
        data={"language": "hi-IN"},
    )
    assert res.status_code == 200
    assert res.json() == {"text": "Cleaned note."}
    assert captured["model"] == "dictate-v1"
    assert captured["language_code"] == "hi-IN"
    assert captured["file"][2] == "audio/webm"

    db = SessionLocal()
    try:
        logs = db.query(UsageLog).filter(UsageLog.service == "dictate").all()
        assert len(logs) == 1
        assert logs[0].credits == round(settings.rate_dictate_per_minute / 2, 4)
    finally:
        db.close()


def test_dictate_maps_odia_language_code(alice, monkeypatch):
    captured = {}
    monkeypatch.setattr(sarvam_client, "client", lambda: _fake_client(captured, text="Odia text."))

    res = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"fake-audio", "audio/webm")},
        data={"language": "od-IN"},
    )
    assert res.status_code == 200
    assert captured["language_code"] == "or-IN"


def test_dictate_falls_back_to_raw_transcript(alice, monkeypatch):
    captured = {}
    monkeypatch.setattr(sarvam_client, "client", lambda: _fake_client(captured, text="", transcript="raw fallback"))

    res = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"fake-audio", "audio/webm")},
        data={"language": "en-IN"},
    )
    assert res.status_code == 200
    assert res.json() == {"text": "raw fallback"}


def test_dictate_rejects_empty_and_oversized_audio(alice):
    empty = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"", "audio/webm")},
        data={"language": "en-IN"},
    )
    assert empty.status_code == 413

    too_big = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"x" * (voice_router.MAX_AUDIO + 1), "audio/webm")},
        data={"language": "en-IN"},
    )
    assert too_big.status_code == 413


def test_dictate_respects_credit_limit(alice, monkeypatch):
    monkeypatch.setattr(settings, "daily_credit_limit", 0.10)
    res = alice.post(
        "/voice/dictate",
        files={"file": ("note.webm", b"fake-audio", "audio/webm")},
        data={"language": "en-IN"},
    )
    assert res.status_code == 429
