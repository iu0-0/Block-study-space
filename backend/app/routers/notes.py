from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, own
from ..models import Note, User
from ..schemas.productivity import NoteIn, NoteOut

router = APIRouter(prefix="/notes", tags=["notes"])


@router.get("", response_model=list[NoteOut])
def list_notes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Note).where(Note.user_id == user.id).order_by(Note.updated_at.desc())).all()


@router.post("", response_model=NoteOut, status_code=201)
def create(body: NoteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = Note(user_id=user.id, content=body.content)
    db.add(note)
    db.commit()
    return note


@router.put("/{note_id}", response_model=NoteOut)
def update(note_id: int, body: NoteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = own(db, Note, note_id, user)
    note.content = body.content
    db.commit()
    return note


@router.delete("/{note_id}", status_code=204)
def remove(note_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own(db, Note, note_id, user))
    db.commit()
