from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models import User
from ..schemas.chat import Language, Speech
from ..services import sarvam_client

router = APIRouter(prefix="/voice", tags=["voice"])
MAX_AUDIO = 2 * 1024 * 1024  # plenty for a 30 second clip


@router.post("/transcribe")
def transcribe(file: UploadFile, language: Language = Form("en-IN"), user: User = Depends(current_user), db: Session = Depends(get_db)):
    audio = file.file.read(MAX_AUDIO + 1)
    if not audio or len(audio) > MAX_AUDIO:
        raise HTTPException(413, "Record a clip of up to 30 seconds.")
    return {"text": sarvam_client.transcribe(db, user.id, audio, file.content_type or "", language)}


@router.post("/dictate")
def dictate(file: UploadFile, language: Language = Form("en-IN"), user: User = Depends(current_user), db: Session = Depends(get_db)):
    audio = file.file.read(MAX_AUDIO + 1)
    if not audio or len(audio) > MAX_AUDIO:
        raise HTTPException(413, "Record a clip of up to 30 seconds.")
    return {"text": sarvam_client.dictate(db, user.id, audio, file.content_type or "", language)}


@router.post("/speak")
def speak(body: Speech, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"audio": sarvam_client.speak(db, user.id, body.text, body.language)}
