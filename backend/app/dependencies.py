"""Who is calling, and are they allowed to?"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Document, User


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode()[:72], hashed.encode())


def make_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=7)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.jwt_secret, algorithm="HS256")


def current_user(session: str | None = Cookie(None), db: Session = Depends(get_db)) -> User:
    try:
        user = db.get(User, int(jwt.decode(session or "", settings.jwt_secret, algorithms=["HS256"])["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        user = None
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admins only.")
    return user


def own(db: Session, model, item_id: int, user: User):
    """Fetch a row only if it belongs to this user. Someone else's row looks like a missing one."""
    item = db.get(model, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Not found.")
    return item


def ready_document(db: Session, document_id: int, user: User) -> Document:
    doc = own(db, Document, document_id, user)
    if doc.status != "ready":
        raise HTTPException(409, doc.error or "This PDF is still being processed.")
    return doc
