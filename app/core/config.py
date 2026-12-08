from typing import Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

STTProviderName = Literal["deepgram_flux", "deepgram", "groq"]
TTSProviderName = Literal["deepgram_flux", "deepgram", "groq"]
LLMProviderName = Literal["groq", "openai", "openrouter"]

class Settings(BaseSettings):

    base_url: str

    # LLM
    llm_provider: LLMProviderName = "groq"
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None

    # STT
    stt_provider: STTProviderName = "deepgram_flux"
    stt_api_key: Optional[str] = None
    stt_model: Optional[str] = None

    # TTS
    tts_provider: TTSProviderName = "deepgram_flux"
    tts_api_key: Optional[str] = None
    tts_voice: Optional[str] = None
    tts_model: Optional[str] = None

    # Database
    database_url: str

    # Exotel Telephony (defaults to Mumbai/India API cluster)
    exotel_account_sid: Optional[str] = None
    exotel_api_key: Optional[str] = None
    exotel_api_token: Optional[str] = None
    exotel_subdomain: str = "api.in.exotel.com"
    exotel_caller_id: Optional[str] = None
    exotel_app_id: Optional[str] = None

    # Audio Recording
    recording_enabled: bool = True
    recording_dir: str = "recordings"

    # S3 / Object storage credentials and endpoint
    aws_endpoint_url_s3: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: Optional[str] = "us-east-2"
    s3_bucket_name: str = "assets"
    s3_force_path_style: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # Ignore extra environment variables not declared above
        extra="ignore",
    )


settings = Settings()
