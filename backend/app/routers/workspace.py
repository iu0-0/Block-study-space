from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models import PomodoroSession, User, UserWorkspace
from ..schemas.productivity import WorkspaceIn, WorkspaceOut

router = APIRouter(prefix="/workspace", tags=["workspace"])


def _focus_minutes(db: Session, user_id: int) -> int:
    query = select(func.coalesce(func.sum(PomodoroSession.minutes), 0)).where(PomodoroSession.user_id == user_id)
    return int(db.scalar(query) or 0)


@router.get("", response_model=WorkspaceOut)
def get_workspace(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(UserWorkspace).where(UserWorkspace.user_id == user.id))
    focus_minutes = _focus_minutes(db, user.id)
    if not row:
        return WorkspaceOut(focusMinutes=focus_minutes, initialized=False)
    return WorkspaceOut(
        notes=row.notes or "",
        todoLists=row.todo_lists or [],
        activeTodoId=row.active_todo_id or "default",
        theme=row.theme if row.theme in {"light", "dark"} else "light",
        language=row.language or "en-IN",
        focusMinutes=focus_minutes,
        initialized=True,
    )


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
    return WorkspaceOut(
        notes=row.notes,
        todoLists=row.todo_lists,
        activeTodoId=row.active_todo_id,
        theme=row.theme,
        language=row.language,
        focusMinutes=_focus_minutes(db, user.id),
        initialized=True,
    )
