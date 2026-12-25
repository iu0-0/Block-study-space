"""The ONLY file that talks to Sarvam. Each function checks the budget, calls, then records the cost."""
import io
import json
import time
from functools import lru_cache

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
    if settings.sarvam_fake:
        return _fake_chat(messages, schema)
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


def transcribe(db, user_id, audio: bytes, content_type: str, language: str) -> str:
    if settings.sarvam_fake:
        return "Sample transcript from the backend."
    cost = settings.rate_stt_per_minute / 2  # charge as a full 30 s clip
    usage.check(db, user_id, cost)
    mime = content_type.split(";")[0] or "audio/webm"
    res = _call(client().speech_to_text.transcribe, file=("speech.webm", io.BytesIO(audio), mime),
                model="saaras:v4", mode="transcribe", language_code=language)
    usage.record(db, user_id, "speech_to_text", cost)
    return res.transcript


def speak(db, user_id, text: str, language: str) -> str:
    """Returns base64 WAV."""
    if language in NO_VOICE:
        raise SarvamError("Voice output is not available in this language.")
    if settings.sarvam_fake:
        return "UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="  # silent WAV
    voice = VOICES.get(language)
    rate = settings.rate_tts_per_1k_chars if voice else settings.rate_tts_v3_per_1k_chars
    cost = len(text) / 1000 * rate
    usage.check(db, user_id, cost)
    res = _call(client().text_to_speech.convert, text=text, language_code=language,
                model="bulbul:v4-flash" if voice else "bulbul:v3", speaker=voice or "shubh")
    usage.record(db, user_id, "text_to_speech", cost)
    return "".join(res.audios)


def translate(db, user_id, text: str, language: str) -> str:
    if settings.sarvam_fake:
        return f"[{language}] {text}"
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
    if settings.sarvam_fake:
        return ["Sample text read from a scanned page."] * pages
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


def _fake_chat(messages, schema):
    if schema and schema.__name__ == "QuizOutput":
        return json.dumps({"questions": [{"question": "Sample question from the backend?", "options": ["One", "Two", "Three", "Four"], "answer": 0, "explanation": "Sample explanation."}]}), []
    if schema:
        return json.dumps({"cards": [{"front": "Sample front", "back": "Sample back"}]}), []
    question = messages[-1]["content"].rsplit("Question:", 1)[-1].strip()
    return f'Sample backend reply (SARVAM_FAKE is on). You asked: "{question}" [page 1]', []
