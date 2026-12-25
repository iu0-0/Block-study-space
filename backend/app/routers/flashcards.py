from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, own, ready_document
from ..models import Flashcard, User
from ..schemas.study import CardsOutput, Review, StudyRequest
from ..services.generation import generate

router = APIRouter(prefix="/flashcards", tags=["flashcards"])
INTERVALS = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16}  # days until a card in this box is due again


def out(card: Flashcard) -> dict:
    return {"id": card.id, "front": card.front, "back": card.back, "box": card.box, "due": card.due}


@router.post("")
def create(body: StudyRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = ready_document(db, body.documentId, user)
    result = generate(db, user.id, doc, "flashcards.txt", CardsOutput)
    cards = [Flashcard(user_id=user.id, document_id=doc.id, front=c.front, back=c.back) for c in result.cards]
    db.add_all(cards)
    db.commit()
    return [out(c) for c in cards]


@router.get("/due")
def due(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Flashcard).where(Flashcard.user_id == user.id, Flashcard.due <= date.today())
    return [out(c) for c in db.scalars(query)]


@router.post("/{card_id}/review")
def review(card_id: int, body: Review, user: User = Depends(current_user), db: Session = Depends(get_db)):
    card = own(db, Flashcard, card_id, user)
    card.box = min(card.box + 1, 5) if body.known else 1
    card.due = date.today() + timedelta(days=INTERVALS[card.box])
    db.commit()
    return out(card)
