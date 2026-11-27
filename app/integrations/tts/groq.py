from typing import Optional

from pipecat.services.groq.tts import GroqTTSService
from app.integrations.tts.base import BaseTTS

class GroqTTS(BaseTTS):
    def create_service(self):
        overrides = {}
        if self.voice:
            overrides["voice"] = self.voice
        if self.model:
            overrides["model"] = self.model
        if overrides:
            return GroqTTSService(
                api_key=self.api_key,
                settings=GroqTTSService.Settings(**overrides),
            )
        return GroqTTSService(api_key=self.api_key)