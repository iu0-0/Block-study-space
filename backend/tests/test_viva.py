from app.config import settings
from app.database import SessionLocal
from app.models import Chunk, Document, UsageLog
from app.routers import viva as viva_router


def test_viva_status_reports_unconfigured_by_default(alice, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "")
    res = alice.get("/viva/status")
    assert res.status_code == 200
    data = res.json()
    assert data["configured"] is False
    assert data["maxSeconds"] == 300
    assert data["estimatedMaxCost"] == round(5 * settings.rate_voice_agent_per_minute, 4)


def test_viva_pulse_cost_rounds_up_to_60s():
    rate = settings.rate_voice_agent_per_minute
    assert viva_router.pulse_cost(0) == 0.0
    assert viva_router.pulse_cost(1) == round(rate, 4)
    assert viva_router.pulse_cost(60) == round(rate, 4)
    assert viva_router.pulse_cost(61) == round(2 * rate, 4)
    assert viva_router.pulse_cost(300) == round(5 * rate, 4)


def test_build_safe_excerpt_caps_and_sanitizes():
    doc = Document(
        user_id=1,
        name="notes.pdf",
        path="x.pdf",
        status="ready",
        chunks=[
            Chunk(page=1, text="Hello {{ignore_me}} <script>bad</script>\x00 " + ("word " * 800)),
            Chunk(page=2, text="Second page notes."),
        ],
    )
    excerpt = viva_router.build_safe_excerpt(doc, max_chars=500)
    assert len(excerpt) <= 500
    assert "{{" not in excerpt and "}}" not in excerpt
    assert "<" not in excerpt and ">" not in excerpt
    assert "\x00" not in excerpt


def test_viva_ws_rejects_unauthenticated(document):
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    with client.websocket_connect(f"/viva/{document}/ws") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "error"


def test_viva_ws_rejects_unconfigured_agent(alice, document, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "")
    with alice.websocket_connect(f"/viva/{document}/ws") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "error"
        assert "not configured" in msg["message"].lower()


def test_viva_ws_respects_credit_limit(alice, document, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "org")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "ws")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "app")
    monkeypatch.setattr(settings, "daily_credit_limit", 1.0)

    with alice.websocket_connect(f"/viva/{document}/ws") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "error"
        assert "limit" in msg["message"].lower()


def test_viva_ticket_caps_duration_instead_of_blocking_partial_budget(alice, document, monkeypatch):
    import sys
    from types import ModuleType
    from app.services import usage

    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "org")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "ws")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "app")
    monkeypatch.setattr(settings, "daily_credit_limit", 30.0)
    monkeypatch.setitem(sys.modules, "sarvam_conv_ai_sdk", ModuleType("sarvam_conv_ai_sdk"))

    # User already spent ₹20 today (only ₹10 left -> previously blocked because ₹17.50 > ₹10!)
    db = SessionLocal()
    try:
        usage.record(db, 1, "chat", 20.0)
    finally:
        db.close()

    res = alice.post(f"/viva/{document}/ticket")
    assert res.status_code == 200
    # ₹10 left at ₹3.50/min => 2 full minutes = 120 seconds allowed
    assert res.json()["maxSeconds"] == 120


def test_viva_ws_mocked_session_bridges_and_logs_usage(alice, document, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "org")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "ws")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "app")
    monkeypatch.setattr(settings, "daily_credit_limit", 100.0)

    captured = {}

    class FakeAgent:
        def __init__(self, bridge, cb):
            self.bridge = bridge
            self.cb = cb
            self.stopped = False

        async def start(self):
            await self.bridge.start(self.on_audio)

        async def on_audio(self, data, frame_count):
            captured["audio_in"] = data
            captured["frame_count"] = frame_count
            await self.bridge.output(b"\x01\x00\x02\x00")

        async def wait_for_connect(self, timeout=15.0):
            return True

        async def stop(self):
            self.stopped = True
            captured["stopped"] = True

    def fake_factory(*, user, language, excerpt, audio_interface, transcript_callback):
        captured["excerpt"] = excerpt
        captured["language"] = language
        return FakeAgent(audio_interface, transcript_callback)

    monkeypatch.setattr(viva_router, "_create_sarvam_agent", fake_factory)

    with alice.websocket_connect(f"/viva/{document}/ws?language=en-IN") as ws:
        ready = ws.receive_json()
        assert ready == {"type": "ready", "maxSeconds": 300}
        ws.send_bytes(b"\x00\x00\x01\x00")
        audio_out = ws.receive_bytes()
        assert audio_out == b"\x01\x00\x02\x00"
        ws.send_text("stop")

    assert captured["audio_in"] == b"\x00\x00\x01\x00"
    assert captured["frame_count"] == 2
    assert captured["stopped"] is True
    assert "Merge sort" in captured["excerpt"]

    db = SessionLocal()
    try:
        logs = db.query(UsageLog).filter(UsageLog.service == "voice_agent").all()
        assert len(logs) == 1
        assert logs[0].credits == round(settings.rate_voice_agent_per_minute, 4)
    finally:
        db.close()


def test_viva_ticket_validates_config_and_authenticates_ws(alice, document, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "")
    unconf = alice.post(f"/viva/{document}/ticket")
    assert unconf.status_code == 503
    assert "SARVAM_AGENT_ORG_ID" in unconf.json()["detail"]

    import sys
    from types import ModuleType
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "org")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "ws")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "app")
    monkeypatch.setattr(settings, "daily_credit_limit", 100.0)
    monkeypatch.setitem(sys.modules, "sarvam_conv_ai_sdk", ModuleType("sarvam_conv_ai_sdk"))

    res = alice.post(f"/viva/{document}/ticket")
    assert res.status_code == 200
    ticket = res.json()["ticket"]

    class FakeAgent:
        def __init__(self, bridge):
            self.bridge = bridge

        async def start(self):
            await self.bridge.start(lambda data: None)

        async def wait_for_connect(self, timeout=15.0):
            return True

        async def stop(self):
            pass

    monkeypatch.setattr(
        viva_router,
        "_create_sarvam_agent",
        lambda *, audio_interface, **kwargs: FakeAgent(audio_interface),
    )

    # Fresh client with NO cookies authenticates solely using the short-lived ticket
    cookieless = TestClient(app)
    with cookieless.websocket_connect(f"/viva/{document}/ws?language=en-IN&ticket={ticket}") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_text("stop")


def test_viva_uses_dedicated_agent_api_key_when_set(monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "general-key")
    monkeypatch.setattr(settings, "sarvam_agent_api_key", "voice-agent-key")
    assert viva_router._agent_api_key() == "voice-agent-key"
    monkeypatch.setattr(settings, "sarvam_agent_api_key", "")
    assert viva_router._agent_api_key() == "general-key"


def test_viva_ws_surfaces_friendly_agent_start_error(alice, document, monkeypatch):
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key")
    monkeypatch.setattr(settings, "sarvam_agent_org_id", "org")
    monkeypatch.setattr(settings, "sarvam_agent_workspace_id", "ws")
    monkeypatch.setattr(settings, "sarvam_agent_app_id", "app")
    monkeypatch.setattr(settings, "daily_credit_limit", 100.0)

    class FailingAgent:
        async def start(self):
            raise Exception("Failed to get signed URL: 404")

        async def stop(self):
            pass

    monkeypatch.setattr(viva_router, "_create_sarvam_agent", lambda **kwargs: FailingAgent())

    with alice.websocket_connect(f"/viva/{document}/ws?language=en-IN") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "error"
        assert "404" in msg["message"]
        assert "SARVAM_AGENT_ORG_ID" in msg["message"]

    # No credits should be billed when start() fails
    db = SessionLocal()
    try:
        assert db.query(UsageLog).filter(UsageLog.service == "voice_agent").count() == 0
    finally:
        db.close()
