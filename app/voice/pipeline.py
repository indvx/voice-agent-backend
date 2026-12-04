from datetime import datetime, timezone
import logging
from typing import Optional

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    UserTurnStoppedMessage,
    AssistantTurnStoppedMessage,
)
from pipecat.processors.audio.vad_processor import VADProcessor

from app.enumeration.calls import CallDirection
from app.integrations.llm.base import BaseLLM
from app.integrations.stt.base import BaseSTT
from app.integrations.tts.base import BaseTTS
from app.tools.mcp_client import create_mcp_client
from app.voice.prompts import OUTBOUND_SYSTEM_PROMPT, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def build_system_prompt(customer=None, call=None, call_purpose: Optional[str] = None) -> str:
    customer_id = customer.id if customer else None
    customer_name = customer.name if customer and customer.name else "Unknown"
    customer_phone = customer.phone_number if customer else None
    preferred_language = (
        customer.preferred_language
        if customer and customer.preferred_language
        else "Not recorded yet"
    )
    contact_preference = (
        customer.contact_preference
        if customer and customer.contact_preference
        else "Not recorded yet"
    )
    call_id = call.id if call else None
    purpose = call_purpose if call_purpose is not None else (call.purpose if call else None)

    if call and call.call_direction == CallDirection.OUTBOUND:
        return OUTBOUND_SYSTEM_PROMPT.format(
            customer_id=customer_id,
            customer_name=customer_name,
            customer_phone_number=customer_phone,
            preferred_language=preferred_language,
            contact_preference=contact_preference,
            call_id=call_id,
            call_purpose=purpose or "Follow up regarding our services.",
        )

    return SYSTEM_PROMPT.format(
        customer_phone_number=customer_phone,
        customer_id=customer_id,
        customer_name=customer_name,
        preferred_language=preferred_language,
        contact_preference=contact_preference,
        call_id=call_id,
        call_purpose=purpose or "Not recorded yet",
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
        self.transcript_entries: list[dict] = []

    def record_message(
        self,
        content: Optional[str],
        timestamp: Optional[str] = None,
        role: str = "user",
        interrupted: bool = False,
    ) -> None:
        text = (content or "").strip()
        if text:
            self.transcript_entries.append(
                {
                    "role": role,
                    "content": text,
                    "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
                    "interrupted": interrupted,
                }
            )

    async def build(self, transport):
        # Load whitelisted CRM tools from FastMCP so the LLM can fetch or update customer details
        self.mcp_client = create_mcp_client()
        tools = await self.mcp_client.tools()

        self.vad = VADProcessor(
            vad_analyzer=SileroVADAnalyzer()
        )

        self.stt = BaseSTT().create_service()
        self.tts = BaseTTS().create_service()
        self.llm = BaseLLM().create_service()

        self.context = LLMContext(
            [
                {
                    "role": "system",
                    "content": build_system_prompt(self.customer, self.call, self.call_purpose),
                }
            ],
            tools=tools,
        )

        user_aggregator, assistant_aggregator = LLMContextAggregatorPair(self.context)

        @user_aggregator.event_handler("on_user_turn_stopped")
        async def on_user_turn_stopped(aggregator, strategy, message: UserTurnStoppedMessage):
            self.record_message(message.content, timestamp=message.timestamp, role="user")

        @assistant_aggregator.event_handler("on_assistant_turn_stopped")
        async def on_assistant_turn_stopped(aggregator, message: AssistantTurnStoppedMessage):
            self.record_message(
                message.content,
                timestamp=message.timestamp,
                role="assistant",
                interrupted=bool(message.interrupted),
            )

        # Bidirectional pipeline: audio input -> VAD -> STT -> LLM -> TTS -> audio output
        return Pipeline(
            [
                transport.input(),
                self.vad,
                self.stt,
                user_aggregator,
                self.llm,
                self.tts,
                transport.output(),
                assistant_aggregator,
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