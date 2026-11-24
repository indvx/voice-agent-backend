import logging

from pipecat.frames.frames import TTSSpeakFrame
from pipecat.pipeline.worker import PipelineWorker
from pipecat.pipeline.task import PipelineParams
from pipecat.workers.runner import WorkerRunner

from voice.transport import VoiceTransport
from voice.pipeline import VoicePipeline
from voice.handlers import VoiceEventHandlers

logger = logging.getLogger(__name__)

class VoiceBot:
    def __init__(self, websocket, call_data, customer=None):
        self.websocket = websocket
        self.call_data = call_data
        self.customer = customer
        self.transport_service = VoiceTransport(websocket=self.websocket, call_data=self.call_data)

    async def run(self):
        transport = self.transport_service.create()
        pipeline = await VoicePipeline().build(transport)

        # Telephony audio streams typically operate at 8kHz
        worker = PipelineWorker(
            pipeline,
            params=PipelineParams(
                audio_in_sample_rate=8000,
                audio_out_sample_rate=8000,
            ),
            app_resources={
                "customer_id": self.customer.id if self.customer else None,
            },
        )

        VoiceEventHandlers().register(transport, worker)

        runner = WorkerRunner()
        await runner.add_workers(worker)

        logger.info(
            "Starting voice pipeline for call: %s",
            self.call_data["call_id"],
        )

        # Personalize greeting if customer name is already known
        greeting = (
            f"Hello {self.customer.name}! How can I help you today?"
            if self.customer and self.customer.name
            else "Hello! How can I help you today?"
        )

        await worker.queue_frame(TTSSpeakFrame(greeting))

        await runner.run()