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
