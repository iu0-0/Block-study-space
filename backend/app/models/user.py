from datetime import datetime, timezone

from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    name: Mapped[str | None] = mapped_column(default=None)
    password_hash: Mapped[str | None] = mapped_column(default=None)
    profile_picture: Mapped[str | None] = mapped_column(Text, default=None)
    auth_provider: Mapped[str] = mapped_column(default="password")
    provider_subject: Mapped[str | None] = mapped_column(unique=True, index=True, default=None)
    role: Mapped[str] = mapped_column(default="student")  # student | admin
    created_at: Mapped[datetime] = mapped_column(default=now)
