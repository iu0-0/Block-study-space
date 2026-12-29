from typing import Literal

from pydantic import BaseModel, Field

from .chat import Language


class NoteIn(BaseModel):
    content: str = Field(max_length=100_000)


class NoteOut(NoteIn):
    id: int


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


class TodoOut(TodoIn):
    id: int


class SessionIn(BaseModel):
    minutes: int = Field(ge=1, le=180)


class TodoListItem(BaseModel):
    id: int | str
    title: str = Field(max_length=200)
    done: bool = False


class TodoListState(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=100)
    todos: list[TodoListItem] = Field(default_factory=list, max_length=200)


class WorkspaceIn(BaseModel):
    notes: str = Field(default="", max_length=100_000)
    todoLists: list[TodoListState] = Field(default_factory=list, max_length=10)
    activeTodoId: str = Field(default="default", max_length=100)
    theme: Literal["light", "dark"] = "light"
    language: Language = "en-IN"


class StreakDay(BaseModel):
    date: str
    label: str
    active: bool
    today: bool = False


class StreakOut(BaseModel):
    streakCount: int = 0
    bestStreak: int = 0
    lastActiveDate: str | None = None
    activeToday: bool = False
    days: list[StreakDay] = Field(default_factory=list)


class WorkspaceOut(WorkspaceIn):
    focusMinutes: int = 0
    initialized: bool = False
    streakCount: int = 0
    bestStreak: int = 0
    lastActiveDate: str | None = None
    activeToday: bool = False
    days: list[StreakDay] = Field(default_factory=list)
