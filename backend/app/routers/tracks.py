import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..dependencies import admin_user, current_user
from ..models import Track, User

router = APIRouter(prefix="/tracks", tags=["music"])


@router.get("")
def list_tracks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": t.id, "title": t.title, "licence": t.licence} for t in db.scalars(select(Track))]


@router.get("/{track_id}/file")
def play(track_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    track = db.get(Track, track_id)
    if not track:
        raise HTTPException(404, "Not found.")
    return FileResponse(track.path, media_type="audio/mpeg")


@router.post("", status_code=201)
def add(file: UploadFile, title: str = Form(..., max_length=100), licence: str = Form(..., max_length=200),
        admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    data = file.file.read(15 * 1024 * 1024 + 1)
    if len(data) > 15 * 1024 * 1024 or not (file.filename or "").lower().endswith(".mp3"):
        raise HTTPException(415, "Upload an MP3 of up to 15 MB.")
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / f"{uuid.uuid4().hex}.mp3"
    path.write_bytes(data)
    track = Track(title=title, licence=licence, path=str(path))
    db.add(track)
    db.commit()
    return {"id": track.id}


@router.delete("/{track_id}", status_code=204)
def remove(track_id: int, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    track = db.get(Track, track_id)
    if track:
        Path(track.path).unlink(missing_ok=True)
        db.delete(track)
        db.commit()
