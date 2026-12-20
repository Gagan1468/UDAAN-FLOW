from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Udaan Flow"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False

    # Database & Redis
    database_url: str = "postgresql+asyncpg://udaan_app:udaan_dev_only@localhost:5432/udaan_flow"
    redis_url: str = "redis://localhost:6379/0"
    use_in_memory_redis: bool = False

    # Security keys (must be overridden via env in staging/production)
    secret_key: str = Field(default="dev-only-insecure-secret-key-change-in-prod-32chars")
    mfa_encryption_key: str = Field(default="")

    # Cookie & Session settings
    session_cookie_name: str = "udaan_session"
    csrf_cookie_name: str = "udaan_csrf"
    session_ttl_minutes: int = 60 * 24 * 365  # Persistent 1-year session unless explicitly logged out or revoked
    mfa_challenge_ttl_seconds: int = 300
    cookie_secure: bool = True
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # Rate limiting & brute-force
    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 300
    api_rate_limit_requests: int = 120
    api_rate_limit_window_seconds: int = 60

    # File upload constraints
    upload_dir: str = "./storage/auth_docs"
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    face_attendance_dir: str = ""  # optional local folder sync; empty disables it

    # Real Payment Gateway (Razorpay) — set via environment variables, never hardcoded
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    # Developer Super-Admin Panel key (set via DEVELOPER_PANEL_KEY env var)
    developer_panel_key: str = ""

    # Mobile App Auto-Updater metadata
    mobile_latest_version_code: int = 6
    mobile_latest_version_name: str = "1.0.6"
    mobile_apk_download_url: str = "https://udaan-flow.vercel.app/downloads/udaan-flow.apk"
    mobile_apk_sha256: str = "e598e2f17153284e4e9cfdfb549c5b3f82adecf7d74080cd963b08b5626a4b8b"
    mobile_release_notes: str = "Teacher/Staff attendance mode, real-time Email/WhatsApp alerts, and Play Store release signing."
    mobile_force_update: bool = False

    # Automated Email (SMTP) & WhatsApp Cloud API Alerts
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.environment in ("staging", "production"):
            if self.debug:
                raise ValueError("debug must be False in staging/production")
            if "dev-only" in self.secret_key or len(self.secret_key) < 32:
                raise ValueError("SECRET_KEY must be at least 32 chars in staging/production")
            if not self.mfa_encryption_key:
                raise ValueError("MFA_ENCRYPTION_KEY must be set in staging/production")
            if not self.cookie_secure:
                raise ValueError("cookie_secure must be True in staging/production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
