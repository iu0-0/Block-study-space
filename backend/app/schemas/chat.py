from typing import Literal

from pydantic import BaseModel, Field

Language = Literal["en-IN", "hi-IN", "bn-IN", "ta-IN", "te-IN", "mr-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN", "as-IN", "ur-IN"]


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    language: Language = "en-IN"


class Action(BaseModel):
    name: Literal["add_todo", "start_timer", "save_note", "make_quiz", "make_flashcards"]
    value: str = ""


class Answer(BaseModel):
    text: str
    pages: list[int] = []
    actions: list[Action] = []


class MessageOut(BaseModel):
    id: int
    role: Literal["user", "bot"]
    text: str
    pages: list[int] = []


class Speech(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    language: Language = "en-IN"


class Translation(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: Language
