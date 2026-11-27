from pipecat.services.groq.llm import GroqLLMService

from app.integrations.llm.base import BaseLLM


class GroqLLM(BaseLLM):
    def create_service(self) -> GroqLLMService:
        if self.model:
            return GroqLLMService(
                api_key=self.api_key,
                settings=GroqLLMService.Settings(model=self.model),
            )
        return GroqLLMService(api_key=self.api_key)
