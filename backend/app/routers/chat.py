import re
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, own, ready_document
from ..models import Document, Message, User
from ..schemas.chat import Answer, MessageOut, Question
from ..services import retrieval, sarvam_client, tools

router = APIRouter(prefix="/chat", tags=["chat"])
PROMPT = (Path(__file__).parent.parent / "prompts" / "answer.txt").read_text(encoding="utf-8")
NAMES = {"en-IN": "English", "hi-IN": "Hindi", "bn-IN": "Bengali", "ta-IN": "Tamil", "te-IN": "Telugu", "mr-IN": "Marathi",
         "gu-IN": "Gujarati", "kn-IN": "Kannada", "ml-IN": "Malayalam", "pa-IN": "Punjabi", "od-IN": "Odia",
         "as-IN": "Assamese", "ur-IN": "Urdu"}
NOT_COVERED = "The PDF does not cover this."
UNVERIFIED = "Note: this answer has no page reference, so check it against your PDF."
HISTORY_LIMIT = 6


def search_words(db, user_id: int, question: str) -> str:
    """Keyword search only reads English letters, so translate other scripts first."""
    if all(ch.isascii() for ch in question if ch.isalpha()):
        return question
    try:
        return sarvam_client.translate(db, user_id, question, "en-IN")
    except sarvam_client.SarvamError:
        return question  # search still works, just less precisely


@router.get("/{document_id}/history", response_model=list[MessageOut])
def history(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = own(db, Document, document_id, user)
    rows = db.scalars(
        select(Message)
        .where(Message.user_id == user.id, Message.document_id == doc.id)
        .order_by(Message.id)
    ).all()
    return [MessageOut(id=row.id, role=row.role, text=row.text, pages=row.pages or []) for row in rows]


@router.post("/{document_id}", response_model=Answer)
def ask(document_id: int, body: Question, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = ready_document(db, document_id, user)
    history = list(reversed(
        db.scalars(
            select(Message)
            .where(Message.user_id == user.id, Message.document_id == doc.id)
            .order_by(Message.id.desc())
            .limit(HISTORY_LIMIT)
        ).all()
    ))
    query = search_words(db, user.id, body.question)
    if not retrieval.topic_tokens(query):
        previous = next((m.text for m in reversed(history) if m.role == "user"), "")
        if previous:
            query = search_words(db, user.id, previous)
    chunks = retrieval.find(doc, query)
    messages = [{"role": "system", "content": PROMPT.format(language=NAMES[body.language])}]
    for item in history:
        messages.append({"role": "assistant" if item.role == "bot" else "user", "content": item.text[:1500]})
    messages.append({"role": "user", "content": f"PDF passages:\n{retrieval.as_context(chunks)}\n\nQuestion: {body.question}"})
    text, calls = sarvam_client.chat(db, user.id, messages, tools=tools.TOOLS)
    actions, confirmation = tools.to_actions(calls)
    text = text.strip() or confirmation or "I could not produce an answer. Please ask again."
    # report only pages the answer cites AND that we really sent
    sent = {c.page for c in chunks}
    pages = sorted({int(n) for n in re.findall(r"\[page (\d+)\]", text)} & sent)
    # remove citations of pages we never sent, then flag answers left without any source
    text = re.sub(r"\s*\[page (\d+)\]", lambda m: m[0] if int(m[1]) in sent else "", text)
    if not pages and not calls and NOT_COVERED not in text:
        text = f"{text}\n\n{UNVERIFIED}"
    db.add_all([Message(user_id=user.id, document_id=doc.id, role="user", text=body.question),
                Message(user_id=user.id, document_id=doc.id, role="bot", text=text, pages=pages)])
    db.commit()
    return Answer(text=text, pages=pages, actions=actions)