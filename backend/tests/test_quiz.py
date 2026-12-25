import pytest
from pydantic import ValidationError

from app.schemas.study import Question
from app.services.tools import to_actions


def test_quiz_and_flashcards(alice, document):
    quiz = alice.post("/quizzes", json={"documentId": document}).json()
    assert len(quiz[0]["options"]) == 4
    card = alice.post("/flashcards", json={"documentId": document}).json()[0]
    assert alice.post(f"/flashcards/{card['id']}/review", json={"known": True}).json()["box"] == 2


def test_bad_question_is_refused():
    with pytest.raises(ValidationError):
        Question(question="q", options=["a", "a", "b", "c"], answer=0, explanation="e")


def test_only_known_tools_run():
    actions, _ = to_actions([("delete_everything", {}), ("add_todo", {"title": "Revise"})])
    assert actions == [{"name": "add_todo", "value": "Revise"}]
