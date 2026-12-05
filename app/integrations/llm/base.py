import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class BaseLLM:
    def __init__(self):
        self.provider = (settings.llm_provider or "groq").strip().lower()
        self.api_key = (settings.llm_api_key or "").strip()
        self.model = (settings.llm_model or "").strip() or None

        if not self.api_key:
            raise RuntimeError(f"LLM_API_KEY is required for LLM provider '{self.provider}'")

    def create_service(self):
        if type(self) is not BaseLLM:
            raise NotImplementedError(f"{type(self).__name__} must implement create_service()")

        # Local imports avoid circular dependency between BaseLLM and its subclasses
        from app.integrations.llm.groq import GroqLLM
        from app.integrations.llm.openai import OpenAILLM
        from app.integrations.llm.openrouter import OpenRouterLLM

        providers = {
            "groq": GroqLLM,
            "openai": OpenAILLM,
            "openrouter": OpenRouterLLM,
        }
        provider_cls = providers.get(self.provider)
        if not provider_cls:
            raise RuntimeError(f"Unsupported LLM_PROVIDER: '{self.provider}'")

        logger.info("Initializing LLM provider=%s", self.provider)
        return provider_cls().create_service()
