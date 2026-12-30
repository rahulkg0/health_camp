import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_database_url() -> str:
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        driver = "postgresql+psycopg2://" if os.getenv("VERCEL") else "postgresql+psycopg://"
        if env_url.startswith("postgres://"):
            return env_url.replace("postgres://", driver, 1)
        if env_url.startswith("postgresql://"):
            return env_url.replace("postgresql://", driver, 1)
        return env_url
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/hc_vercel.db"
    return "postgresql+psycopg://hc_user:hc_password@postgres:5432/health_camp"


def _default_frontend_url() -> str:
    if os.getenv("FRONTEND_URL"):
        return os.getenv("FRONTEND_URL", "http://localhost:3000")
    if os.getenv("VERCEL_PROJECT_PRODUCTION_URL"):
        return f"https://{os.getenv('VERCEL_PROJECT_PRODUCTION_URL')}"
    if os.getenv("VERCEL_URL"):
        return f"https://{os.getenv('VERCEL_URL')}"
    return "http://localhost:3000"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "School Health Camp Management System"
    SCHOOL_NAME: str = "CM Shri Yamuna Vihar"
    CAMP_NAME: str = "Annual Student Health & Wellness Camp 2026"
    CAMP_CODE: str = "HC-2026"

    DATABASE_URL: str = _default_database_url()
    SECRET_KEY: str = "change-this-super-secret-jwt-key-in-production-32chars"
    BACKUP_ENCRYPTION_KEY: str = ""  # Base64 Fernet key; generated/derived if empty
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    FRONTEND_URL: str = _default_frontend_url()

    # WhatsApp Business Cloud API
    WHATSAPP_ENABLED: bool = False
    WHATSAPP_API_VERSION: str = "v21.0"
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_TEMPLATE_NAME: str = "health_camp_report"

    # Privacy & Data Retention
    DEFAULT_RETENTION_DAYS: int = 365
    REPORTS_DIR: str = "/tmp/hc_reports"
    BACKUPS_DIR: str = "/tmp/hc_backups"

    # QR Report Access & OTP Delivery
    REPORT_TOKEN_TTL_DAYS: int = 30
    OTP_TTL_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    DOWNLOAD_LINK_TTL_SECONDS: int = 300
    OTP_PROVIDER: str = "none"  # none | twilio | whatsapp_cloud | webhook
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    OTP_WEBHOOK_URL: str = ""
    OTP_WEBHOOK_SECRET: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
