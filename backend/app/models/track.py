from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Track(Base):
    __tablename__ = "tracks"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    path: Mapped[str]
    licence: Mapped[str]
