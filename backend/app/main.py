import logging
import threading

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .routers import auth, chat, documents, flashcards, notes, pomodoro, quizzes, todos, tracks, translate, voice
from .services.sarvam_client import SarvamError
from .services import embeddings

logging.basicConfig(level=logging.INFO)
if settings.jwt_secret.startswith("change-me"):
    logging.warning("Set JWT_SECRET in .env before other people use this.")

app = FastAPI(title="Block Study Space API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_origin_regex=r"https?://((localhost|127\.0\.0\.1|\[::1\])(:\d+)?|([a-zA-Z0-9-]+\.)*vercel\.app)",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def warm_embedding_model():
    def load():
        try:
            embeddings.warm()
            logging.info("Embedding model ready.")
        except Exception:
            logging.exception("Could not preload the embedding model.")

    threading.Thread(target=load, daemon=True, name="embedding-model-warmup").start()


@app.exception_handler(SarvamError)
def sarvam_failed(request: Request, error: SarvamError):
    return JSONResponse({"detail": str(error)}, status_code=502)


for module in (auth, documents, chat, voice, translate, quizzes, flashcards, notes, todos, pomodoro, tracks):
    app.include_router(module.router)
    app.include_router(module.router, prefix="/api")


@app.get("/health")
def health():
    return {"ok": True, "sarvam_configured": bool(settings.sarvam_api_key)}


@app.get("/api/health")
def api_health():
    return {"ok": True, "sarvam_configured": bool(settings.sarvam_api_key)}
