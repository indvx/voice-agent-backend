import logging

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
)
from pipecat.processors.audio.vad_processor import VADProcessor
from pipecat.services.groq.llm import GroqLLMService
# from pipecat.services.groq.stt import GroqSTTService
# from pipecat.services.groq.tts import GroqTTSService
from pipecat.services.deepgram.flux.stt import DeepgramFluxSTTService
from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService

from core.config import settings
from voice.prompts import SYSTEM_PROMPT
from tools.customer_tools import (
    get_customer_information,
    check_missing_customer_details,
    update_customer_information,
)
logger = logging.getLogger(__name__)


class VoicePipeline:

    def __init__(self):
        self.vad = None
        self.stt = None
        self.llm = None
        self.tts = None
        self.context = None

    def build(self, transport):

        self.vad = VADProcessor(
            vad_analyzer=SileroVADAnalyzer()
        )

        # self.stt = GroqSTTService(api_key=settings.llm_api_key)
        # Eager end-of-turn lowers conversational latency
        self.stt = DeepgramFluxSTTService(
            api_key=settings.deepgram_api_key,
            enable_eager_end_of_turn=True,
            settings=DeepgramFluxSTTService.Settings(
                min_confidence=0.3,
            ),
        )

        # self.tts = GroqTTSService(
        #     api_key=settings.llm_api_key,
        #     settings=GroqTTSService.Settings(
        #         voice=settings.voice
        #     ),
        # )
        self.tts = DeepgramFluxTTSService(
            api_key=settings.deepgram_api_key,
            settings=DeepgramFluxTTSService.Settings(
                voice=settings.voice,
            ),
        )

        self.llm = GroqLLMService(
            api_key=settings.llm_api_key,
            settings=GroqLLMService.Settings(
                model=settings.model_name
            ),
        )

        self.context = LLMContext(
            [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                }
            ],
            tools=[
                get_customer_information,
                check_missing_customer_details,
                update_customer_information,
            ],
        )

        context_pair = LLMContextAggregatorPair(self.context)

        # Bidirectional pipeline: audio input -> VAD -> STT -> LLM -> TTS -> audio output
        return Pipeline(
            [
                transport.input(),
                self.vad,
                self.stt,
                context_pair.user(),
                self.llm,
                self.tts,
                transport.output(),
                context_pair.assistant(),
            ]
        )