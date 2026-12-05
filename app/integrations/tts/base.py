import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class BaseTTS:
    def __init__(self):
        self.provider = (settings.tts_provider or "deepgram_flux").strip().lower()
        self.api_key = (settings.tts_api_key or "").strip()
        self.model = (settings.tts_model or "").strip() or None
        self.voice = (settings.tts_voice or "").strip() or None

        if not self.api_key:
            raise RuntimeError(f"TTS_API_KEY is required for TTS provider '{self.provider}'")

    def create_service(self):
        if type(self) is not BaseTTS:
            raise NotImplementedError(f"{type(self).__name__} must implement create_service()")

        # Local imports avoid circular dependency between BaseTTS and its subclasses
        from app.integrations.tts.deepgram import DeepgramFluxTTS, DeepgramTTS
        from app.integrations.tts.groq import GroqTTS

        providers = {
            "deepgram_flux": DeepgramFluxTTS,
            "deepgram": DeepgramTTS,
            "groq": GroqTTS,
        }
        provider_cls = providers.get(self.provider)
        if not provider_cls:
            raise RuntimeError(f"Unsupported TTS_PROVIDER: '{self.provider}'")

        logger.info("Initializing TTS provider=%s voice=%s", self.provider, self.voice or "default")
        return provider_cls().create_service()
