import logging
from typing import Optional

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
from app.enumeration.calls import CallDirection
from app.tools.mcp_client import create_mcp_client
from app.voice.prompts import OUTBOUND_SYSTEM_PROMPT, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def build_system_prompt(customer=None, call=None, call_purpose: Optional[str] = None) -> str:
    customer_id = customer.id if customer else None
    customer_phone = customer.phone_number if customer else None

    if call and call.call_direction == CallDirection.OUTBOUND:
        return OUTBOUND_SYSTEM_PROMPT.format(
            customer_id=customer_id,
            customer_name=customer.name if customer and customer.name else "Unknown",
            customer_phone_number=customer_phone,
            call_purpose=call_purpose or "Follow up regarding our services.",
        )

    return SYSTEM_PROMPT.format(
        customer_phone_number=customer_phone,
        customer_id=customer_id,
    )


class VoicePipeline:

    def __init__(self, customer=None, call=None, call_purpose: Optional[str] = None):
        self.vad = None
        self.stt = None
        self.llm = None
        self.tts = None
        self.context = None
        self.mcp_client = None
        self.customer = customer
        self.call = call
        self.call_purpose = call_purpose

    async def build(self, transport):
        # Load whitelisted CRM tools from FastMCP so the LLM can fetch or update customer details
        self.mcp_client = create_mcp_client()
        tools = await self.mcp_client.tools()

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
                    "content": build_system_prompt(self.customer, self.call, self.call_purpose),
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

    async def close(self):
        if self.mcp_client is not None:
            try:
                await self.mcp_client.close()
            except Exception:
                logger.exception("Failed closing MCP client")
            finally:
                self.mcp_client = None