from fastapi.testclient import TestClient

from app.main import app


def test_login_logout(alice):
    assert alice.get("/auth/me").json()["email"] == "alice@example.com"
    alice.post("/auth/logout")
    assert alice.get("/auth/me").status_code == 401


def test_wrong_password_and_duplicate(alice):
    client = TestClient(app)
    assert client.post("/auth/login", json={"email": "alice@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.post("/auth/register", json={"email": "alice@example.com", "password": "password123"}).status_code == 409


def test_profile_fields_are_stored(alice):
    me = alice.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["name"] == "alice"

    res = alice.put("/auth/profile", json={
        "name": "Alice Student",
        "profile_picture": "data:image/jpeg;base64,aGVsbG8=",
    })
    assert res.status_code == 200
    assert res.json()["name"] == "Alice Student"
    assert res.json()["profile_picture"].startswith("data:image/")


def test_students_cannot_add_music(alice):
    res = alice.post("/tracks", data={"title": "x", "licence": "CC0"}, files={"file": ("a.mp3", b"x", "audio/mpeg")})
    assert res.status_code == 403


def test_change_password_flow(alice):
    wrong = alice.post("/auth/change-password", json={"current_password": "wrongpass1", "new_password": "newpassword1"})
    assert wrong.status_code == 401

    same = alice.post("/auth/change-password", json={"current_password": "password123", "new_password": "password123"})
    assert same.status_code == 422

    ok = alice.post("/auth/change-password", json={"current_password": "password123", "new_password": "newpassword1"})
    assert ok.status_code == 200

    client = TestClient(app)
    assert client.post("/auth/login", json={"email": "alice@example.com", "password": "password123"}).status_code == 401
    assert client.post("/auth/login", json={"email": "alice@example.com", "password": "newpassword1"}).status_code == 200


def test_forgot_and_reset_password_flow(alice, monkeypatch):
    from app.config import settings
    from app.routers import auth as auth_router

    monkeypatch.setattr(settings, "smtp_host", "")
    monkeypatch.setattr(settings, "smtp_from", "")
    unconf = alice.post("/auth/forgot-password", json={"email": "alice@example.com"})
    assert unconf.status_code == 503

    sent = {}

    def fake_send(to_email, reset_url, token):
        sent["to"] = to_email
        sent["url"] = reset_url
        sent["token"] = token

    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_from", "no-reply@example.com")
    monkeypatch.setattr(auth_router, "_send_reset_email", fake_send)

    # Unknown email returns the same generic response and sends nothing
    unknown = alice.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.status_code == 200
    assert sent == {}

    req = alice.post("/auth/forgot-password", json={"email": "alice@example.com"})
    assert req.status_code == 200
    assert sent["to"] == "alice@example.com"
    assert "token" in sent

    bad = alice.post("/auth/reset-password", json={"token": "not-a-valid-token", "new_password": "resetpassword1"})
    assert bad.status_code == 400

    ok = alice.post("/auth/reset-password", json={"token": sent["token"], "new_password": "resetpassword1"})
    assert ok.status_code == 200

    # Reusing the same token must fail because password fingerprint changed
    replay = alice.post("/auth/reset-password", json={"token": sent["token"], "new_password": "anotherpassword1"})
    assert replay.status_code == 400

    client = TestClient(app)
    assert client.post("/auth/login", json={"email": "alice@example.com", "password": "resetpassword1"}).status_code == 200
