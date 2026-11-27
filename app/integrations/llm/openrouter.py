from pipecat.services.openrouter.llm import OpenRouterLLMService

from app.integrations.llm.base import BaseLLM


class OpenRouterLLM(BaseLLM):
    def create_service(self) -> OpenRouterLLMService:
        if self.model:
            return OpenRouterLLMService(
                api_key=self.api_key,
                settings=OpenRouterLLMService.Settings(model=self.model),
            )
        return OpenRouterLLMService(api_key=self.api_key)
