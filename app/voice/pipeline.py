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
from pipecat.services.groq.tts import GroqTTSService
from pipecat.services.deepgram.flux.stt import DeepgramFluxSTTService
from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService

from app.core.config import settings
from app.voice.prompts import SYSTEM_PROMPT
from app.tools.mcp_client import create_mcp_client
logger = logging.getLogger(__name__)


class VoicePipeline:

    def __init__(self, customer = None):
        self.vad = None
        self.stt = None
        self.llm = None
        self.tts = None
        self.context = None
        self.customer = customer

    async def build(self, transport):
        
        client = create_mcp_client()
        tools = await client.tools()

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
                    "content": SYSTEM_PROMPT.format(
                        customer_phone_number = self.customer.phone_number if self.customer else None,
                        customer_id = self.customer.id if self.customer else None
                    ),
                }
            ],
            tools=tools,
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