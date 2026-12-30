from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "School Health Camp Management System"
    SCHOOL_NAME: str = "CM Shri Yamuna Vihar"
    CAMP_NAME: str = "Annual Student Health & Wellness Camp 2026"
    CAMP_CODE: str = "HC-2026"

    DATABASE_URL: str = "postgresql+psycopg://hc_user:hc_password@postgres:5432/health_camp"
    SECRET_KEY: str = "change-this-super-secret-jwt-key-in-production-32chars"
    BACKUP_ENCRYPTION_KEY: str = ""  # Base64 Fernet key; generated/derived if empty
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    FRONTEND_URL: str = "http://localhost:3000"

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
