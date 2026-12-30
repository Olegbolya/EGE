from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "sqlite:///./ege_local.db"
    JWT_SECRET: str = "dev-insecure-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 168

    # Closed beta is independent from commercial content publication.
    BETA_MODE: bool = False
    BETA_LOCAL_TEST: bool = False  # synthetic data only; never on a public server
    BETA_LEGAL_DIR: str = ""  # operator-provided approved documents
    BETA_RELEASE_READY: bool = False  # operator sign-off after the deployment checklist
    BETA_LLM_ENABLED: bool = False
    BETA_LLM_MAX_KOPEKS: int = 0
    BETA_TTS_ENABLED: bool = False
    BETA_TTS_MAX_KOPEKS: int = 0  # conservative upper bound for ONE provider call
    BETA_DAILY_LIMIT_KOPEKS: int = 0
    BETA_USER_DAILY_LIMIT_KOPEKS: int = 0
    # Technical retention defaults, NOT an approved legal policy.
    BETA_MONITOR_TOKEN: str = ""
    BETA_BACKUP_RETENTION_DAYS: int = 14
    BETA_LOG_RETENTION_DAYS: int = 7
    BETA_ERASURE_LEDGER_DIR: str = ""
    BETA_ERASURE_LEDGER_KEY: str = ""  # Fernet key; a separate protected volume and secret.
    BETA_ERASURE_POLICY_REF: str = ""  # Filled by the operator after approving the retention policy.
    BETA_BACKUP_STATUS_FILE: str = ""
    BETA_BACKUP_MAX_AGE_HOURS: int = 26
    BETA_MIN_FREE_DISK_MB: int = 512
    ENABLE_DEMO_LOGIN: bool = True
    PUBLICATION_MODE: Literal["development", "commercial"] = "development"  # development | commercial

    # NPD (Self-employed 422-FZ) & billing feature flags
    ENABLE_AUTO_RENEW: bool = False  # Default one-time period payment; subscription support preserved
    NPD_ANNUAL_LIMIT_RUB: int = 2_400_000
    PAYMENTS_PAUSED_NPD_LIMIT: bool = False

    # Legal executor / operator configuration (leave empty until owner fills real data — NEVER invent!)
    LEGAL_EXECUTOR_FIO: str = ""
    LEGAL_EXECUTOR_INN: str = ""
    LEGAL_EXECUTOR_STATUS: str = "Физическое лицо — плательщик налога на профессиональный доход (НПД)"
    LEGAL_CONTACT_EMAIL: str = ""
    LEGAL_POSTAL_ADDRESS: str = ""
    LEGAL_DOCS_DATE: str = ""
    LEGAL_DOCS_VERSION: str = "draft-2026-03.1"

    LLM_BASE_URL: str = ""
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""
    LLM_TIMEOUT_SEC: float = 15.0

    LLM_FALLBACK_BASE_URL: str = ""
    LLM_FALLBACK_API_KEY: str = ""
    LLM_FALLBACK_MODEL: str = ""

    YANDEX_TTS_API_KEY: str = ""
    YANDEX_FOLDER_ID: str = ""
    YANDEX_TTS_VOICE_MATH: str = "denis"
    YANDEX_TTS_VOICE_INF: str = "vasily"

    CORS_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:8000,http://127.0.0.1:8000,"
        "http://localhost:8088,http://127.0.0.1:8088,"
        "http://95.105.7.135:8088"
    )
    MEDIA_DIR: str = "/app/media"

    # Login providers. Credentials must come from the deployment environment.
    PUBLIC_BASE_URL: str = ""
    VK_CLIENT_ID: str = ""
    YANDEX_CLIENT_ID: str = ""
    YANDEX_CLIENT_SECRET: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    @property
    def email_delivery_configured(self) -> bool:
        return bool(self.SMTP_HOST.strip() and self.SMTP_FROM.strip())

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
