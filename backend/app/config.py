from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Every setting can be overridden in the .env file at the project root."""
    model_config = SettingsConfigDict(env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"), extra="ignore")

    sarvam_api_key: str = ""
    database_url: str = f"sqlite:///{BACKEND_DIR / 'study.db'}"
    jwt_secret: str = "change-me-to-a-long-random-string"
    cookie_secure: bool = False  # production PostgreSQL deployments also use Secure cross-site cookies
    frontend_origin: str = "http://localhost:5173"
    upload_dir: Path = BACKEND_DIR / "uploads"
    max_upload_mb: int = 20
    max_pages: int = 100

    # Credit protection (1 credit = Rs 1)
    daily_credit_limit: float = 30
    total_credit_limit: float = 1000

    # Rates used to ESTIMATE spend. Check them against your Sarvam dashboard.
    rate_chat_in_per_million: float = 10
    rate_chat_out_per_million: float = 25
    rate_embed_per_million: float = 2.0
    rate_prism_per_million: float = 4.0
    rate_stt_per_minute: float = 0.49
    rate_dictate_per_minute: float = 0.50
    rate_tts_per_1k_chars: float = 2
    rate_tts_v3_per_1k_chars: float = 3
    rate_translate_per_1k_chars: float = 2
    rate_parse_per_page: float = 0.5
    rate_voice_agent_per_minute: float = 3.50

    # Sarvam Voice Agents (Samvaad) — backend-only, never exposed to the browser
    sarvam_agent_api_key: str = ""
    sarvam_agent_org_id: str = ""
    sarvam_agent_workspace_id: str = ""
    sarvam_agent_app_id: str = ""

    # Optional SMTP settings for password reset emails
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True


settings = Settings()
