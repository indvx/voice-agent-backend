from pipecat.services.openai.llm import OpenAILLMService

from app.integrations.llm.base import BaseLLM


class OpenAILLM(BaseLLM):
    def create_service(self) -> OpenAILLMService:
        if self.model:
            return OpenAILLMService(
                api_key=self.api_key,
                settings=OpenAILLMService.Settings(model=self.model),
            )
        return OpenAILLMService(api_key=self.api_key)
