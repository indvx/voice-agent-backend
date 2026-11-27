from pipecat.services.deepgram.flux.stt import DeepgramFluxSTTService
from pipecat.services.deepgram.stt import DeepgramSTTService

from app.integrations.stt.base import BaseSTT


class DeepgramFluxSTT(BaseSTT):
    def create_service(self) -> DeepgramFluxSTTService:
        stt_settings = DeepgramFluxSTTService.Settings(min_confidence=0.3)
        if self.model:
            stt_settings = DeepgramFluxSTTService.Settings(
                min_confidence=0.3,
                model=self.model
            )

        return DeepgramFluxSTTService(
            api_key=self.api_key,
            enable_eager_end_of_turn=True,
            settings=stt_settings,
        )


class DeepgramSTT(BaseSTT):
    def create_service(self) -> DeepgramSTTService:
        if self.model:
            return DeepgramSTTService(
                api_key=self.api_key,
                settings=DeepgramSTTService.Settings(model=self.model),
            )
        return DeepgramSTTService(api_key=self.api_key)
