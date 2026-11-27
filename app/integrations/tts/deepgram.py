from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService
from pipecat.services.deepgram.tts import DeepgramTTSService

from app.integrations.tts.base import BaseTTS


class DeepgramFluxTTS(BaseTTS):
    def create_service(self):
        chosen_voice = self.voice or self.model
        if chosen_voice:
            return DeepgramFluxTTSService(
                api_key=self.api_key,
                settings=DeepgramFluxTTSService.Settings(voice=chosen_voice),
            )
        return DeepgramFluxTTSService(api_key=self.api_key)


class DeepgramTTS(BaseTTS):
    def create_service(self):
        chosen_voice = self.voice or self.model
        if chosen_voice:
            return DeepgramTTSService(
                api_key=self.api_key,
                settings=DeepgramTTSService.Settings(voice=chosen_voice),
            )
        return DeepgramTTSService(api_key=self.api_key)
