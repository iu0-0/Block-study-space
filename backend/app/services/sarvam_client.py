"""The ONLY file that talks to Sarvam. Each function checks the budget, calls, then records the cost."""
import io
import json
import time
from functools import lru_cache

import httpx
from sarvamai import SarvamAI

from ..config import settings
from . import usage

# Bulbul v4 Flash voices per language. Languages not listed here use a Bulbul v3 voice.
VOICES = {
    "en-IN": "aparna_en_edtech", "hi-IN": "ritu_hi_edtech", "bn-IN": "roopa_bn_conversational",
    "ta-IN": "gokul_ta_narration", "te-IN": "kavitha_te_narration", "mr-IN": "soham_mr_narration",
    "gu-IN": "pooja_gu_conversational", "kn-IN": "chaitra_kn_narration", "pa-IN": "harpreet_pa_narration",
}
NO_VOICE = {"as-IN", "ur-IN"}
DICTATE_LANGUAGE_MAP = {"od-IN": "or-IN"}  # /v2/dictate uses or-IN for Odia
EMBEDDINGS_URL = "https://api.sarvam.ai/v2/embeddings"
PRISM_ROUTE_CRITERIA = {
    "pdf_question": "A question asking to explain, summarize, define, compare, or look up information from the student's uploaded PDF.",
    "outside_pdf": "An explicit request for information beyond or outside the PDF, from general knowledge, or not present in the PDF.",
    "task_todo": "An explicit request to add a task to the student's to-do list.",
    "task_timer": "An explicit request to start a Pomodoro or focus timer.",
    "task_note": "An explicit request to save text to the student's notes.",
    "task_quiz": "An explicit request to create or open a quiz.",
    "task_flashcards": "An explicit request to create or open flashcards.",
}


class SarvamError(Exception):
    pass


@lru_cache
def client() -> SarvamAI:
    if not settings.sarvam_api_key:
        raise SarvamError("SARVAM_API_KEY is missing from .env")
    return SarvamAI(api_subscription_key=settings.sarvam_api_key)


def _call(fn, **kwargs):
    try:
        return fn(**kwargs)
    except Exception as error:  # network, rate limit, bad request
        status = getattr(error, "status_code", None)
        if status == 429:
            raise SarvamError("Sarvam is busy. Wait a few seconds and try again.") from error
        raise SarvamError(f"Sarvam request failed ({status or type(error).__name__}).") from error


def chat(db, user_id, messages, *, tools=None, schema=None, max_tokens=1200):
    """Returns (text, tool_calls) where tool_calls is a list of (name, arguments dict)."""
    tokens_in = sum(len(m["content"]) for m in messages) / 3  # rough, errs high
    price = lambda i, o: (i * settings.rate_chat_in_per_million + o * settings.rate_chat_out_per_million) / 1e6
    usage.check(db, user_id, price(tokens_in, max_tokens))
    kwargs = dict(model="sarvam-105b", messages=messages, max_tokens=max_tokens, temperature=0.2, reasoning_effort="none")
    if tools:
        kwargs.update(tools=tools, tool_choice="auto")
    if schema:
        kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema()}}
    res = _call(client().chat.completions_v2, **kwargs)
    used = res.usage
    usage.record(db, user_id, "chat", price(used.prompt_tokens, used.completion_tokens) if used else price(tokens_in, max_tokens))
    message = res.choices[0].message
    calls = []
    for call in message.tool_calls or []:
        try:
            calls.append((call.function.name, json.loads(call.function.arguments or "{}")))
        except json.JSONDecodeError:
            pass
    return message.content or "", calls


def embed(db, user_id, texts: list[str], *, kind: str = "document") -> list[list[float]]:
    """Embed texts via Token Factory POST /v2/embeddings using embeddinggemma-2 (768-dim unit vectors)."""
    if not texts:
        return []
    if not settings.sarvam_api_key:
        raise SarvamError("SARVAM_API_KEY is missing from .env")
    prefix = "task: search result | query: " if kind == "query" else "title: none | text: "
    inputs = [f"{prefix}{text}" for text in texts]
    tokens_in = sum(len(item) for item in inputs) / 3  # conservative estimate
    price = lambda i: (i * settings.rate_embed_per_million) / 1e6
    usage.check(db, user_id, price(tokens_in))
    try:
        res = httpx.post(
            EMBEDDINGS_URL,
            headers={"Authorization": f"Bearer {settings.sarvam_api_key}", "Content-Type": "application/json"},
            json={"model": "embeddinggemma-2", "input": inputs},
            timeout=30.0,
        )
        res.raise_for_status()
        payload = res.json()
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        if status == 429:
            raise SarvamError("Sarvam is busy. Wait a few seconds and try again.") from error
        raise SarvamError(f"Sarvam embeddings request failed ({status or type(error).__name__}).") from error
    prompt_tokens = (payload.get("usage") or {}).get("prompt_tokens")
    usage.record(db, user_id, "embeddings", price(prompt_tokens if prompt_tokens is not None else tokens_in))
    ordered = sorted(payload.get("data") or [], key=lambda item: item.get("index", 0))
    vectors = [item["embedding"] for item in ordered]
    if len(vectors) != len(texts):
        raise SarvamError("Sarvam embeddings returned an unexpected vector count.")
    return vectors


def classify_message(db, user_id, question: str, *, has_history: bool = False) -> tuple[str | None, float]:
    """Route a chat message using sarvam-prism (POST /v2/systemone). Returns (choice, confidence)."""
    tokens_in = (len(question) + 250) / 3  # includes instructions and criteria
    price = lambda i: (i * settings.rate_prism_per_million) / 1e6
    usage.check(db, user_id, price(tokens_in))
    state = {"message": question, "has_conversation_history": has_history}
    questions = {
        "route": {
            "type": "choice",
            "instructions": (
                "Classify the student's message into one route. Choose outside_pdf ONLY if the student "
                "explicitly asks for information beyond, outside, or not present in the PDF or from general knowledge."
            ),
            "criteria": PRISM_ROUTE_CRITERIA,
        }
    }
    res = _call(client().decisions.create, model="sarvam-prism", state=state, questions=questions)
    used = getattr(res, "usage", None)
    input_tokens = getattr(used, "input_tokens", None) if used else None
    usage.record(db, user_id, "prism", price(input_tokens if input_tokens is not None else tokens_in))
    answer = (getattr(res, "answers", None) or {}).get("route")
    if answer is None:
        return None, 0.0
    choice = getattr(answer, "choice", None)
    confidence = float(getattr(answer, "confidence", 0.0) or 0.0)
    return choice, confidence


def transcribe(db, user_id, audio: bytes, content_type: str, language: str) -> str:
    cost = settings.rate_stt_per_minute / 2  # charge as a full 30 s clip
    usage.check(db, user_id, cost)
    mime = content_type.split(";")[0] or "audio/webm"
    res = _call(client().speech_to_text.transcribe, file=("speech.webm", io.BytesIO(audio), mime),
                model="saaras:v4", mode="transcribe", language_code=language)
    usage.record(db, user_id, "speech_to_text", cost)
    return res.transcript


def dictate(db, user_id, audio: bytes, content_type: str, language: str) -> str:
    """Turn a clip of up to 30 seconds into clean, punctuated text via POST /v2/dictate."""
    cost = settings.rate_dictate_per_minute / 2  # charge as a full 30 s clip
    usage.check(db, user_id, cost)
    mime = content_type.split(";")[0] or "audio/webm"
    dictate_lang = DICTATE_LANGUAGE_MAP.get(language, language)
    res = _call(client().dictate.transcribe, file=("note.webm", io.BytesIO(audio), mime),
                model="dictate-v1", language_code=dictate_lang)
    usage.record(db, user_id, "dictate", cost)
    return res.text or res.transcript or ""


def speak(db, user_id, text: str, language: str) -> str:
    """Returns base64 WAV."""
    if language in NO_VOICE:
        raise SarvamError("Voice output is not available in this language.")
    voice = VOICES.get(language)
    rate = settings.rate_tts_per_1k_chars if voice else settings.rate_tts_v3_per_1k_chars
    cost = len(text) / 1000 * rate
    usage.check(db, user_id, cost)
    res = _call(client().text_to_speech.convert, text=text, language_code=language,
                model="bulbul:v4-flash" if voice else "bulbul:v3", speaker=voice or "shubh")
    usage.record(db, user_id, "text_to_speech", cost)
    return "".join(res.audios)


def translate(db, user_id, text: str, language: str) -> str:
    cost = len(text) / 1000 * settings.rate_translate_per_1k_chars
    usage.check(db, user_id, cost)
    res = _call(client().text.translate, input=text, source_language_code="auto",
                target_language_code=language, model="sarvam-translate:v1") if len(text) > 1000 else \
        _call(client().text.translate, input=text, source_language_code="auto",
              target_language_code=language, model="mayura:v1", mode="modern-colloquial")
    usage.record(db, user_id, "translate", cost)
    return res.translated_text


def read_scanned_pdf(db, user_id, pdf: bytes, pages: int, timeout: int = 300) -> list[str]:
    """OCR up to 10 pages with Sarvam Vision. Returns one string per page."""
    cost = pages * settings.rate_parse_per_page
    usage.check(db, user_id, cost)
    doc_ai = client().doc_ai
    job = _call(doc_ai.parse, file=[("pages.pdf", pdf, "application/pdf")], language="en-IN", output_format="md")
    usage.record(db, user_id, "parse", cost)  # charged once the job is accepted
    deadline = time.monotonic() + timeout
    while True:
        status = _call(doc_ai.get_status, job_id=job.job_id).status
        if status in {"completed", "partially_completed"}:
            break
        if status in {"failed", "rejected"} or time.monotonic() > deadline:
            raise SarvamError("Could not read the scanned pages.")
        time.sleep(5)
    result = _call(doc_ai.get_results, job_id=job.job_id)
    found = sorted(result.documents[0].pages or [], key=lambda p: p.page_num or 0)
    texts = ["\n".join(b.text or "" for b in sorted(p.blocks or [], key=lambda b: b.reading_order or 0)) for p in found]
    return (texts + [""] * pages)[:pages]
