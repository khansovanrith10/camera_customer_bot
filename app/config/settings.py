from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    telegram_bot_token: str = ""
    admin_chat_id: Optional[int] = None

    # Gemini AI
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_temperature: float = 0.4
    gemini_max_output_tokens: int = 800

    # PostgreSQL
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/camera_bot"

    # Shop metadata
    shop_name: str = "Trada Technology"
    shop_phone: str = "+855 963870566"
    shop_location: str = "Street 1966, Phnom Penh"
    shop_hours: str = "Mon-Sat, 8:00 AM - 5:00 PM"

    # General
    default_language: str = "en"
    log_level: str = "INFO"

    @field_validator("admin_chat_id", mode="before")
    @classmethod
    def parse_optional_int(cls, value: object) -> Optional[int]:
        if value in (None, "", "null", "None"):
            return None
        return int(str(value).strip())

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_async_postgres_url(cls, value: str) -> str:
        """Ensure SQLAlchemy uses the asyncpg driver for PostgreSQL URLs."""
        url = str(value).strip()
        if url.startswith("postgres://"):
            return "postgresql+asyncpg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+asyncpg://" + url[len("postgresql://") :]
        return url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
