import logging
from typing import Optional

from pipecat.frames.frames import TTSSpeakFrame
from pipecat.pipeline.task import PipelineParams
from pipecat.pipeline.worker import PipelineWorker
from pipecat.workers.runner import WorkerRunner

from app.enumeration.calls import CallDirection
from app.voice.handlers import VoiceEventHandlers
from app.voice.pipeline import VoicePipeline
from app.voice.transport import VoiceTransport

logger = logging.getLogger(__name__)


def build_initial_greeting(customer=None, call=None, call_purpose: Optional[str] = None) -> str:
    name = f" {customer.name}" if customer and customer.name else ""
    purpose = call_purpose if call_purpose is not None else (call.purpose if call else None)

    if call and call.call_direction == CallDirection.OUTBOUND:
        if purpose:
            return f"Hello{name}! I am calling regarding {purpose}. Is now a good time to talk?"
        return f"Hello{name}! I am calling to follow up regarding our services. Is now a good time to talk?"

    if name:
        return f"Hello{name}! How can I help you today?"
    return "Hello! How can I help you today?"


class VoiceBot:
    def __init__(self, websocket, call_data, customer=None, call=None, call_purpose: Optional[str] = None):
        self.websocket = websocket
        self.call_data = call_data
        self.customer = customer
        self.call = call
        self.call_purpose = call_purpose if call_purpose is not None else (call.purpose if call else None)
        self.transport_service = VoiceTransport(websocket=self.websocket, call_data=self.call_data)
        self.pipeline_builder = VoicePipeline(
            customer=self.customer,
            call=self.call,
            call_purpose=self.call_purpose,
        )

    async def run(self):
        transport = self.transport_service.create()
        pipeline = await self.pipeline_builder.build(transport)

        # Telephony audio streams typically operate at 8kHz
        worker = PipelineWorker(
            pipeline,
            params=PipelineParams(
                audio_in_sample_rate=8000,
                audio_out_sample_rate=8000,
            ),
        )

        VoiceEventHandlers().register(transport, worker)

        runner = WorkerRunner()
        await runner.add_workers(worker)

        call_sid = (
            self.call_data.get("call_id")
            or self.call_data.get("call_sid")
            or (self.call.call_sid if self.call else "unknown")
        )
        logger.info(
            "Starting voice pipeline for call: %s",
            call_sid,
        )

        greeting = build_initial_greeting(self.customer, self.call, self.call_purpose)
        await worker.queue_frame(TTSSpeakFrame(greeting))

        try:
            await runner.run()
        finally:
            # Close the MCP HTTP session on disconnect so sockets don't leak across calls
            await self.pipeline_builder.close()
