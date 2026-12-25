from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Every setting can be overridden in the .env file at the project root."""
    model_config = SettingsConfigDict(env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"), extra="ignore")

    sarvam_api_key: str = ""
    sarvam_fake: bool = True  # True = canned replies, no credits spent
    database_url: str = f"sqlite:///{BACKEND_DIR / 'study.db'}"
    jwt_secret: str = "change-me-to-a-long-random-string"
    cookie_secure: bool = False  # set True when served over HTTPS
    frontend_origin: str = "http://localhost:5173"
    upload_dir: Path = BACKEND_DIR / "uploads"
    embedding_model: str = "intfloat/multilingual-e5-small"  # "hash" = tiny stand-in for tests
    max_upload_mb: int = 20
    max_pages: int = 100

    # Credit protection (1 credit = Rs 1)
    daily_credit_limit: float = 30
    total_credit_limit: float = 1000

    # Rates used to ESTIMATE spend. Check them against your Sarvam dashboard.
    rate_chat_in_per_million: float = 10
    rate_chat_out_per_million: float = 25
    rate_stt_per_minute: float = 0.49
    rate_tts_per_1k_chars: float = 2
    rate_tts_v3_per_1k_chars: float = 3
    rate_translate_per_1k_chars: float = 2
    rate_parse_per_page: float = 0.5


settings = Settings()
