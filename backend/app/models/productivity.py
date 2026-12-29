from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .user import now


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    content: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(default=now, onupdate=now)


class Todo(Base):
    __tablename__ = "todos"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str]
    done: Mapped[bool] = mapped_column(default=False)


class PomodoroSession(Base):
    __tablename__ = "pomodoro_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    minutes: Mapped[int]
    finished_at: Mapped[datetime] = mapped_column(default=now)


class UserWorkspace(Base):
    __tablename__ = "user_workspaces"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    todo_lists: Mapped[list] = mapped_column(JSON, default=list)
    active_todo_id: Mapped[str] = mapped_column(default="default")
    theme: Mapped[str] = mapped_column(default="light")
    language: Mapped[str] = mapped_column(default="en-IN")
    streak_count: Mapped[int] = mapped_column(default=0)
    best_streak: Mapped[int] = mapped_column(default=0)
    last_active_date: Mapped[str | None] = mapped_column(default=None)
    streak_history: Mapped[list] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(default=now, onupdate=now)
