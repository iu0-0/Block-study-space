"""Stops one user, or the whole app, from burning through the credits."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import UsageLog


def spent(db: Session, user_id: int | None = None, since: datetime | None = None) -> float:
    query = select(func.coalesce(func.sum(UsageLog.credits), 0.0))
    if user_id is not None:
        query = query.where(UsageLog.user_id == user_id)
    if since is not None:
        query = query.where(UsageLog.created_at >= since)
    return float(db.scalar(query))


def remaining(db: Session, user_id: int) -> float:
    """How many credits the user can still spend right now (min of daily and total remaining)."""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    daily_left = settings.daily_credit_limit - spent(db, user_id, today)
    total_left = settings.total_credit_limit - spent(db)
    return max(0.0, min(daily_left, total_left))


def check(db: Session, user_id: int, estimate: float) -> None:
    """Call BEFORE spending."""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    if spent(db, user_id, today) + estimate > settings.daily_credit_limit:
        raise HTTPException(429, "Daily study limit reached. It resets tomorrow.")
    if spent(db) + estimate > settings.total_credit_limit:
        raise HTTPException(429, "The app's credit budget is used up.")


def record(db: Session, user_id: int, service: str, credits: float) -> None:
    """Call AFTER a successful request."""
    db.add(UsageLog(user_id=user_id, service=service, credits=round(credits, 4)))
    db.commit()
