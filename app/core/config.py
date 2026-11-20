from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

class Settings(BaseSettings):
    """Loads and validates environment variables from .env on startup."""

    api_key: str
    model_name: str
    voice: str
    deepgram_api_key: Optional[str]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
