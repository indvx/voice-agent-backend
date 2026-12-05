import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class BaseSTT:
    def __init__(self):
        self.provider = (settings.stt_provider or "deepgram_flux").strip().lower()
        self.api_key = (settings.stt_api_key or "").strip()
        self.model = (settings.stt_model or "").strip() or None

        if not self.api_key:
            raise RuntimeError(f"STT_API_KEY is required for STT provider '{self.provider}'")

    def create_service(self):
        if type(self) is not BaseSTT:
            raise NotImplementedError(f"{type(self).__name__} must implement create_service()")

        # Local imports avoid circular dependency between BaseSTT and its subclasses
        from app.integrations.stt.deepgram import DeepgramFluxSTT, DeepgramSTT
        from app.integrations.stt.groq import GroqSTT

        providers = {
            "deepgram_flux": DeepgramFluxSTT,
            "deepgram": DeepgramSTT,
            "groq": GroqSTT,
        }
        provider_cls = providers.get(self.provider)
        if not provider_cls:
            raise RuntimeError(f"Unsupported STT_PROVIDER: '{self.provider}'")

        logger.info("Initializing STT provider=%s", self.provider)
        return provider_cls().create_service()
