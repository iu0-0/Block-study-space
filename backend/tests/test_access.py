def test_other_users_cannot_reach_my_document(alice, bob, document):
    assert bob.get(f"/documents/{document}").status_code == 404
    assert bob.post(f"/chat/{document}", json={"question": "hi"}).status_code == 404
    assert bob.post("/quizzes", json={"documentId": document}).status_code == 404
    assert bob.delete(f"/documents/{document}").status_code == 404
    assert bob.get("/documents").json() == []


def test_other_users_cannot_change_my_todo(alice, bob):
    todo = alice.post("/todos", json={"title": "Mine"}).json()
    assert bob.put(f"/todos/{todo['id']}", json={"title": "Stolen"}).status_code == 404
