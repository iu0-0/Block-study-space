from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models import PomodoroSession, User, UserWorkspace
from ..schemas.productivity import StreakDay, StreakOut, WorkspaceIn, WorkspaceOut

router = APIRouter(prefix="/workspace", tags=["workspace"])
DAY_LETTERS = ("M", "T", "W", "T", "F", "S", "S")


def _focus_minutes(db: Session, user_id: int) -> int:
    query = select(func.coalesce(func.sum(PomodoroSession.minutes), 0)).where(PomodoroSession.user_id == user_id)
    return int(db.scalar(query) or 0)


def _today_iso() -> str:
    return date.today().isoformat()


def _parse_iso(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _streak_payload(row: UserWorkspace | None, today: date | None = None) -> StreakOut:
    today = today or date.today()
    today_iso = today.isoformat()
    yesterday_iso = (today - timedelta(days=1)).isoformat()
    history_set = set((row.streak_history or []) if row else [])
    last_iso = row.last_active_date if row else None
    raw_count = int((row.streak_count or 0) if row else 0)
    best = int((row.best_streak or 0) if row else 0)
    active_today = last_iso == today_iso
    if last_iso in {today_iso, yesterday_iso}:
        current_count = raw_count
    else:
        current_count = 0
    days = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        iso = d.isoformat()
        days.append(StreakDay(
            date=iso,
            label=DAY_LETTERS[d.weekday()],
            active=iso in history_set,
            today=(offset == 0),
        ))
    return StreakOut(
        streakCount=current_count,
        bestStreak=best,
        lastActiveDate=last_iso,
        activeToday=active_today,
        days=days,
    )


def _apply_checkin(row: UserWorkspace, today: date | None = None) -> bool:
    today = today or date.today()
    today_iso = today.isoformat()
    yesterday = today - timedelta(days=1)
    if row.last_active_date == today_iso:
        return False
    prev = _parse_iso(row.last_active_date)
    if prev == yesterday:
        row.streak_count = int(row.streak_count or 0) + 1
    else:
        row.streak_count = 1
    row.last_active_date = today_iso
    row.best_streak = max(int(row.best_streak or 0), row.streak_count)
    history = [d for d in (row.streak_history or []) if isinstance(d, str)]
    if today_iso not in history:
        history.append(today_iso)
    # Keep the last 30 active days sorted
    row.streak_history = sorted(set(history))[-30:]
    return True


def _to_workspace_out(row: UserWorkspace | None, focus_minutes: int) -> WorkspaceOut:
    streak = _streak_payload(row)
    if not row:
        return WorkspaceOut(focusMinutes=focus_minutes, initialized=False, **streak.model_dump())
    return WorkspaceOut(
        notes=row.notes or "",
        todoLists=row.todo_lists or [],
        activeTodoId=row.active_todo_id or "default",
        theme=row.theme if row.theme in {"light", "dark"} else "light",
        language=row.language or "en-IN",
        focusMinutes=focus_minutes,
        initialized=True,
        **streak.model_dump(),
    )


@router.get("", response_model=WorkspaceOut)
def get_workspace(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(UserWorkspace).where(UserWorkspace.user_id == user.id))
    return _to_workspace_out(row, _focus_minutes(db, user.id))


@router.put("", response_model=WorkspaceOut)
def save_workspace(body: WorkspaceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(UserWorkspace).where(UserWorkspace.user_id == user.id))
    if not row:
        row = UserWorkspace(user_id=user.id)
        db.add(row)
    row.notes = body.notes
    row.todo_lists = [item.model_dump() for item in body.todoLists]
    row.active_todo_id = body.activeTodoId
    row.theme = body.theme
    row.language = body.language
    db.commit()
    db.refresh(row)
    return _to_workspace_out(row, _focus_minutes(db, user.id))


@router.post("/checkin", response_model=StreakOut)
def checkin(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(UserWorkspace).where(UserWorkspace.user_id == user.id))
    if not row:
        row = UserWorkspace(user_id=user.id)
        db.add(row)
    _apply_checkin(row)
    db.commit()
    db.refresh(row)
    return _streak_payload(row)
