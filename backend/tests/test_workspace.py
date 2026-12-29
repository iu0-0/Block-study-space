def test_workspace_requires_auth(alice):
    alice.post("/auth/logout")
    assert alice.get("/workspace").status_code == 401
    assert alice.put("/workspace", json={"notes": "nope"}).status_code == 401


def test_workspace_backup_persists_and_is_isolated(alice, bob):
    initial = alice.get("/workspace")
    assert initial.status_code == 200
    assert initial.json()["initialized"] is False
    assert initial.json()["focusMinutes"] == 0

    payload = {
        "notes": "Gradient descent minimizes loss.",
        "todoLists": [
            {
                "id": "ml",
                "name": "ML Exam",
                "todos": [{"id": 1, "title": "Revise overfitting", "done": True}],
            }
        ],
        "activeTodoId": "ml",
        "theme": "dark",
        "language": "hi-IN",
    }
    saved = alice.put("/workspace", json=payload)
    assert saved.status_code == 200
    assert saved.json()["initialized"] is True

    assert alice.post("/pomodoro", json={"minutes": 25}).status_code == 201

    reloaded = alice.get("/workspace")
    assert reloaded.status_code == 200
    data = reloaded.json()
    assert data["notes"] == payload["notes"]
    assert data["todoLists"] == payload["todoLists"]
    assert data["activeTodoId"] == "ml"
    assert data["theme"] == "dark"
    assert data["language"] == "hi-IN"
    assert data["focusMinutes"] == 25

    bob_data = bob.get("/workspace").json()
    assert bob_data["initialized"] is False
    assert bob_data["notes"] == ""
    assert bob_data["todoLists"] == []
    assert bob_data["focusMinutes"] == 0


def test_chat_history_returns_only_owners_messages(alice, bob, document):
    assert alice.get(f"/chat/{document}/history").json() == []
    ask = alice.post(f"/chat/{document}", json={"question": "What is merge sort?"})
    assert ask.status_code == 200

    history = alice.get(f"/chat/{document}/history")
    assert history.status_code == 200
    items = history.json()
    assert [m["role"] for m in items] == ["user", "bot"]
    assert items[0]["text"] == "What is merge sort?"

    assert bob.get(f"/chat/{document}/history").status_code == 404


def test_workspace_streak_checkin_and_persistence(alice, bob):
    from datetime import date, timedelta
    from app.database import SessionLocal
    from app.models import User, UserWorkspace

    first = alice.post("/workspace/checkin")
    assert first.status_code == 200
    data = first.json()
    assert data["streakCount"] == 1
    assert data["bestStreak"] == 1
    assert data["activeToday"] is True
    assert len(data["days"]) == 7
    assert data["days"][-1]["active"] is True

    # Calling checkin again on the same day does not double-increment
    again = alice.post("/workspace/checkin").json()
    assert again["streakCount"] == 1
    assert again["bestStreak"] == 1

    # Simulate yesterday active -> increments streak to 4
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "alice@example.com").one()
        ws = db.query(UserWorkspace).filter(UserWorkspace.user_id == user.id).one()
        ws.streak_count = 3
        ws.best_streak = 5
        ws.last_active_date = yesterday
        ws.streak_history = [yesterday]
        db.commit()
    finally:
        db.close()

    next_day = alice.post("/workspace/checkin").json()
    assert next_day["streakCount"] == 4
    assert next_day["bestStreak"] == 5

    # Bob's streak is independent
    bob_ws = bob.get("/workspace").json()
    assert bob_ws["streakCount"] == 0
    assert bob_ws["activeToday"] is False
