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
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
from pipecat.processors.audio.vad_processor import VADProcessor

from app.core.config import settings
from app.enumeration.calls import CallDirection
from app.integrations.llm.base import BaseLLM
from app.integrations.stt.base import BaseSTT
from app.integrations.tts.base import BaseTTS
from app.services.recording_service import RecordingService
from app.tools.mcp_client import create_mcp_client
from app.voice.prompts import build_system_prompt
from pipecat.audio.utils import pcm_to_wav


logger = logging.getLogger(__name__)

class VoicePipeline:

    def __init__(self, customer=None, call=None, call_purpose: Optional[str] = None):
        self.vad = None
        self.stt = None
        self.llm = None
        self.tts = None
        self.audio_buffer: Optional[AudioBufferProcessor] = None
        self.context = None
        self.mcp_client = None
        self.customer = customer
        self.call = call
        self.call_purpose = call_purpose
        self.transcript_entries: list[dict] = []
        self.recording_url: Optional[str] = None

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
        self.recording_url = None
        self.audio_buffer = None

        if settings.recording_enabled:
            self.audio_buffer = AudioBufferProcessor(num_channels=1, auto_start_recording=True)

            @self.audio_buffer.event_handler("on_audio_data")
            async def on_audio_data(buffer, audio: bytes, sample_rate: int, num_channels: int):
                if not audio or self.call is None:
                    return
                try:
                    wav_data = pcm_to_wav(audio, sample_rate=sample_rate, num_channels=num_channels)
                    self.recording_url = await RecordingService().save_wav(self.call.id, wav_data)
                except Exception:
                    logger.exception("Failed saving recording for call_id=%s", self.call.id)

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

        processors = [
            transport.input(),
            self.vad,
            self.stt,
            user_aggregator,
            self.llm,
            self.tts,
            transport.output(),
        ]
        if self.audio_buffer is not None:
            processors.append(self.audio_buffer)
        processors.append(assistant_aggregator)

        return Pipeline(processors)

    async def close(self):
        if self.audio_buffer is not None:
            try:
                await self.audio_buffer.stop_recording()
                await self.audio_buffer.cleanup()
            except Exception:
                logger.exception("Failed stopping audio recording")

        if self.mcp_client is not None:
            try:
                await self.mcp_client.close()
            except Exception:
                logger.exception("Failed closing MCP client")
            finally:
                self.mcp_client = None
