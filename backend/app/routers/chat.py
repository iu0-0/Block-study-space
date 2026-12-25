import re
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, ready_document
from ..models import Message, User
from ..schemas.chat import Answer, Question
from ..services import retrieval, sarvam_client, tools

router = APIRouter(prefix="/chat", tags=["chat"])
PROMPT = (Path(__file__).parent.parent / "prompts" / "answer.txt").read_text()
NAMES = {"en-IN": "English", "hi-IN": "Hindi", "bn-IN": "Bengali", "ta-IN": "Tamil", "te-IN": "Telugu", "mr-IN": "Marathi",
         "gu-IN": "Gujarati", "kn-IN": "Kannada", "ml-IN": "Malayalam", "pa-IN": "Punjabi", "od-IN": "Odia",
         "as-IN": "Assamese", "ur-IN": "Urdu"}


@router.post("/{document_id}", response_model=Answer)
def ask(document_id: int, body: Question, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = ready_document(db, document_id, user)
    chunks = retrieval.find(doc, body.question)
    messages = [
        {"role": "system", "content": PROMPT.format(language=NAMES[body.language])},
        {"role": "user", "content": f"PDF passages:\n{retrieval.as_context(chunks)}\n\nQuestion: {body.question}"},
    ]
    text, calls = sarvam_client.chat(db, user.id, messages, tools=tools.TOOLS)
    actions, confirmation = tools.to_actions(calls)
    text = text.strip() or confirmation or "I could not produce an answer. Please ask again."
    # report only pages the answer cites AND that we really sent
    sent = {c.page for c in chunks}
    pages = sorted({int(n) for n in re.findall(r"\[page (\d+)\]", text)} & sent)
    db.add_all([Message(user_id=user.id, document_id=doc.id, role="user", text=body.question),
                Message(user_id=user.id, document_id=doc.id, role="bot", text=text, pages=pages)])
    db.commit()
    return Answer(text=text, pages=pages, actions=actions)
