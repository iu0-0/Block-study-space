from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models import PomodoroSession, User
from ..schemas.productivity import SessionIn

router = APIRouter(prefix="/pomodoro", tags=["pomodoro"])


@router.post("", status_code=201)
def finish(body: SessionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(PomodoroSession(user_id=user.id, minutes=body.minutes))
    db.commit()
    return {"ok": True}


@router.get("/total")
def total(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(func.coalesce(func.sum(PomodoroSession.minutes), 0)).where(PomodoroSession.user_id == user.id)
    return {"minutes": db.scalar(query)}
