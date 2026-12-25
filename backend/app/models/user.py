from datetime import datetime, timezone

from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(default="student")  # student | admin
    created_at: Mapped[datetime] = mapped_column(default=now)
