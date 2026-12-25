from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user
from ..models import User
from ..schemas.chat import Translation
from ..services import sarvam_client

router = APIRouter(tags=["translate"])


@router.post("/translate")
def translate(body: Translation, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"text": sarvam_client.translate(db, user.id, body.text, body.language)}
