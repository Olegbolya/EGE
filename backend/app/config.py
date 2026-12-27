from __future__ import annotations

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

    ENABLE_DEMO_LOGIN: bool = True
    PUBLICATION_MODE: str = "development"  # development | commercial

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

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
