from pipecat.services.groq.stt import GroqSTTService

from app.integrations.stt.base import BaseSTT


class GroqSTT(BaseSTT):
    def create_service(self) -> GroqSTTService:
        if self.model:
            return GroqSTTService(
                api_key=self.api_key,
                settings=GroqSTTService.Settings(model=self.model),
            )
        return GroqSTTService(api_key=self.api_key)
