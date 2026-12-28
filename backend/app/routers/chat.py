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
NOT_COVERED_TEXT = {
    "en-IN": "The PDF does not cover this.",
    "hi-IN": "पीडीएफ में इसकी जानकारी नहीं है।",
    "bn-IN": "পিডিএফ-এ এই বিষয়টি নেই।",
    "ta-IN": "PDF-இல் இதைப் பற்றிய தகவல் இல்லை.",
    "te-IN": "PDFలో ఈ అంశం గురించి సమాచారం లేదు.",
    "mr-IN": "पीडीएफमध्ये याची माहिती नाही.",
    "gu-IN": "PDF માં આ વિષયની માહિતી નથી.",
    "kn-IN": "PDF ನಲ್ಲಿ ಈ ವಿಷಯದ ಬಗ್ಗೆ ಮಾಹಿತಿ ಇಲ್ಲ.",
    "ml-IN": "PDF-ൽ ഈ വിഷയത്തെക്കുറിച്ചുള്ള വിവരങ്ങൾ ഇല്ല.",
    "pa-IN": "PDF ਵਿੱਚ ਇਸ ਬਾਰੇ ਜਾਣਕਾਰੀ ਨਹੀਂ ਹੈ।",
    "od-IN": "PDFରେ ଏହି ବିଷୟର ସୂଚନା ନାହିଁ।",
    "as-IN": "PDF-ত এই বিষয়টোৰ বিষয়ে তথ্য নাই।",
    "ur-IN": "PDF میں اس موضوع کا احاطہ نہیں کیا گیا ہے۔",
}
OUTSIDE_PREFIXES = {
    "en-IN": "Not from your PDF:",
    "hi-IN": "आपकी PDF से नहीं:",
    "bn-IN": "আপনার PDF থেকে নয়:",
    "ta-IN": "உங்கள் PDF-இல் இருந்து அல்ல:",
    "te-IN": "మీ PDF నుండి కాదు:",
    "mr-IN": "तुमच्या PDF मधून नाही:",
    "gu-IN": "તમારા PDF માંથી નથી:",
    "kn-IN": "ನಿಮ್ಮ PDF ನಿಂದ ಅಲ್ಲ:",
    "ml-IN": "നിങ്ങളുടെ PDF-ൽ നിന്നല്ല:",
    "pa-IN": "ਤੁਹਾਡੀ PDF ਤੋਂ ਨਹੀਂ:",
    "od-IN": "ଆପଣଙ୍କ PDFରୁ ନୁହେଁ:",
    "as-IN": "আপোনাৰ PDF-ৰ পৰা নহয়:",
    "ur-IN": "آپ کی PDF سے نہیں:",
}
UNVERIFIED = "Note: this answer has no page reference, so check it against your PDF."
HISTORY_LIMIT = 6
PRISM_CONFIDENCE_THRESHOLD = 0.80
TASK_ROUTE_TO_TOOL = {
    "task_todo": "add_todo",
    "task_timer": "start_timer",
    "task_note": "save_note",
    "task_quiz": "make_quiz",
    "task_flashcards": "make_flashcards",
}
PAGE_REF_RE = re.compile(r"\s*\[page (\d+)\]")
FOLLOWUP_RE = re.compile(r"\b(it|its|this|that|these|those|they|them|their|same|above|previous|another|more|again)\b", re.IGNORECASE)
OUTSIDE_REQUEST_RE = re.compile(
    r"\b("
    r"beyond\s+(?:(?:the|my|this)\s+)?pdf|"
    r"outside\s+(?:(?:the|my|this)\s+)?pdf|"
    r"not\s+(?:(?:present|included|covered|found|available|mentioned|given)\s+)?(?:in|by)\s+(?:(?:the|my|this)\s+)?pdf|"
    r"absent\s+from\s+(?:(?:the|my|this)\s+)?pdf|"
    r"more\s+than\s+(?:what(?:'s| is)\s+)?(?:in\s+)?(?:(?:the|my|this)\s+)?pdf|"
    r"general\s+knowledge|"
    r"(?:your\s+)?own\s+knowledge|"
    r"from\s+outside|"
    r"extra\s+(?:info|information|details?|context)"
    r")\b",
    re.IGNORECASE,
)


def asked_outside_pdf(text: str) -> bool:
    return bool(OUTSIDE_REQUEST_RE.search(text or ""))


def _find_outside_split(text: str, prefix: str) -> int:
    for marker in (prefix, OUTSIDE_PREFIXES["en-IN"]):
        idx = text.lower().find(marker.lower())
        if idx != -1:
            return idx
    return -1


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
    recent = list(reversed(
        db.scalars(
            select(Message)
            .where(Message.user_id == user.id, Message.document_id == doc.id)
            .order_by(Message.id.desc())
            .limit(HISTORY_LIMIT)
        ).all()
    ))
    raw_query = search_words(db, user.id, body.question)
    query = raw_query
    has_topics = bool(retrieval.topic_tokens(query))
    is_short_followup = not has_topics or (len(query.split()) <= 8 and bool(FOLLOWUP_RE.search(query)))
    if is_short_followup:
        previous = next((m.text for m in reversed(recent) if m.role == "user"), "")
        if previous:
            previous_query = search_words(db, user.id, previous)
            query = previous_query if not has_topics else f"{previous_query} {query}"
    chunks = retrieval.find(doc, query, db=db, user_id=user.id)
    # Use sarvam-prism only to route. On failure or low confidence, fall back to current behavior
    # and never allow outside knowledge from an unsure classification.
    prism_route, prism_confidence = None, 0.0
    try:
        candidate, conf = sarvam_client.classify_message(db, user.id, body.question, has_history=bool(recent))
        if candidate and conf >= PRISM_CONFIDENCE_THRESHOLD:
            prism_route, prism_confidence = candidate, conf
    except Exception:
        prism_route, prism_confidence = None, 0.0

    outside_prefix = OUTSIDE_PREFIXES[body.language]
    messages = [{"role": "system", "content": PROMPT.format(language=NAMES[body.language], outside_prefix=outside_prefix)}]
    for item in recent:
        messages.append({"role": "assistant" if item.role == "bot" else "user", "content": item.text[:1500]})
    messages.append({"role": "user", "content": f"PDF passages:\n{retrieval.as_context(chunks)}\n\nQuestion: {body.question}"})
    selected_tools = tools.TOOLS
    if prism_route in TASK_ROUTE_TO_TOOL:
        target_name = TASK_ROUTE_TO_TOOL[prism_route]
        selected_tools = [t for t in tools.TOOLS if t["function"]["name"] == target_name] or tools.TOOLS
    text, calls = sarvam_client.chat(db, user.id, messages, tools=selected_tools)
    actions, confirmation = tools.to_actions(calls)
    text = text.strip() or confirmation or "I could not produce an answer. Please ask again."

    # Never allow outside knowledge on an unsure Prism result or without explicit user wording.
    regex_outside = asked_outside_pdf(body.question) or asked_outside_pdf(raw_query)
    if prism_route == "outside_pdf":
        allow_outside = regex_outside
    elif prism_route is not None:
        allow_outside = False
    else:
        allow_outside = regex_outside
    split_idx = _find_outside_split(text, outside_prefix)
    is_outside_reply = allow_outside and split_idx != -1

    # report only pages the answer cites AND that we really sent
    sent = {c.page for c in chunks}
    if is_outside_reply:
        pdf_part = text[:split_idx]
        outside_part = PAGE_REF_RE.sub("", text[split_idx:])
        pages = sorted({int(n) for n in re.findall(r"\[page (\d+)\]", pdf_part)} & sent)
        pdf_part = PAGE_REF_RE.sub(lambda m: m[0] if int(m[1]) in sent else "", pdf_part)
        text = (pdf_part + outside_part).strip()
    else:
        pages = sorted({int(n) for n in re.findall(r"\[page (\d+)\]", text)} & sent)
        text = PAGE_REF_RE.sub(lambda m: m[0] if int(m[1]) in sent else "", text)

    is_not_covered = NOT_COVERED in text
    if is_not_covered:
        text = text.replace(NOT_COVERED, NOT_COVERED_TEXT[body.language])

    if not pages and not calls and not is_not_covered and not is_outside_reply:
        text = f"{text}\n\n{UNVERIFIED}"
    db.add_all([Message(user_id=user.id, document_id=doc.id, role="user", text=body.question),
                Message(user_id=user.id, document_id=doc.id, role="bot", text=text, pages=pages)])
    db.commit()
    return Answer(text=text, pages=pages, actions=actions)
