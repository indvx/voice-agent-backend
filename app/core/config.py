from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

class Settings(BaseSettings):
    
    base_url: str
    
    llm_api_key: str
    model_name: str
    voice: str
    deepgram_api_key: Optional[str] = None

    database_url: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # Ignore extra environment variables not declared above
        extra="ignore",
    )


settings = Settings()
