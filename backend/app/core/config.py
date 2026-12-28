from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local", "../.env", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_name: str = "TaxLens AI"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    secret_key: str = Field(
        default="dev-only-change-me-to-a-long-random-secret-key-min-32-chars",
        min_length=24,
    )
    encryption_key: str | None = None
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    allowed_origin_regex: str | None = None
    frontend_url: str = "http://localhost:3000"

    # Database (SQLite local fallback; Neon Lakebase Postgres in production)
    database_url: str = "sqlite:///./data/taxlens.db"
    database_url_unpooled: str | None = None
    db_echo: bool = False

    # Cookies / Sessions
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None
    csrf_enabled: bool = True

    # Storage
    storage_backend: Literal["local", "s3"] = "local"
    local_storage_path: str = "./data/uploads"
    s3_endpoint_url: str | None = None
    s3_region: str = "ap-south-1"
    s3_bucket: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    max_upload_size_mb: int = 20
    signed_url_ttl_seconds: int = 600

    # AI Providers
    ai_default_provider: Literal["gemini", "openrouter", "openai_compat", "local", "none"] = "none"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    openrouter_api_key: str | None = None
    openrouter_model: str = "google/gemini-2.5-flash"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openai_compat_api_key: str | None = None
    openai_compat_base_url: str | None = None
    openai_compat_model: str = "gpt-4o-mini"
    local_llm_base_url: str | None = None
    local_llm_model: str = "llama3.2"
    embedding_provider: Literal["none", "gemini", "openai_compat"] = "none"
    embedding_model: str = "text-embedding-004"
    ai_request_timeout_seconds: int = 45
    ai_max_retries: int = 2
    ai_max_tokens: int = 4096
    ai_daily_cost_limit_usd: float = 10.0

    # OCR
    ocr_engine_preference: Literal["auto", "paddleocr", "tesseract", "pymupdf_only"] = "auto"

    # Authorized GSTIN live API (optional)
    gstin_api_provider: Literal["none", "masters_india", "custom"] = "none"
    gstin_api_base_url: str | None = None
    gstin_api_key: str | None = None

    # Google OAuth (optional)
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None

    # Email / SMTP (optional)
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "no-reply@taxlens.local"
    smtp_use_tls: bool = True

    # Razorpay (optional; never simulates production payments)
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None
    razorpay_mode: Literal["sandbox", "live"] = "sandbox"

    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = 120
    auth_rate_limit_per_minute: int = 20

    # Admin bootstrap (optional explicit env var)
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    # Knowledge sync
    gov_sync_timeout_seconds: int = 20
    gov_sync_user_agent: str = "TaxLensAI-ComplianceBot/1.0 (+https://taxlens.example/bot)"

    @field_validator("database_url", "database_url_unpooled")
    @classmethod
    def normalize_db_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        # Render/Neon sometimes supply postgres:// which SQLAlchemy 2.x rejects
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value[len("postgres://") :]
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return "postgresql+psycopg://" + value[len("postgresql://") :]
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
