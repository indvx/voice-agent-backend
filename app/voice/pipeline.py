import logging

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.workers.runner import WorkerRunner
from pipecat.pipeline.task import PipelineParams
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
)
from pipecat.processors.audio.vad_processor import VADProcessor
from pipecat.services.groq.llm import GroqLLMService
from pipecat.services.groq.stt import GroqSTTService
from pipecat.services.groq.tts import GroqTTSService
from pipecat.services.deepgram.flux.stt import DeepgramFluxSTTService
from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService
from pipecat.serializers.exotel import ExotelFrameSerializer
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketTransport,
    FastAPIWebsocketParams,
)
from core.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a helpful, conversational voice assistant. "
    "Respond in 1-2 concise sentences suitable for spoken audio. "
    "Avoid markdown formatting."
)


async def run_voice_pipeline(websocket, call_data, customer=None):

    serializer = ExotelFrameSerializer(
        stream_sid=call_data["stream_id"],
        call_sid=call_data["call_id"],
    )

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=False,
            serializer=serializer,
        ),
    )

    vad = VADProcessor(
        vad_analyzer=SileroVADAnalyzer()
    )

    # speech_to_text = GroqSTTService(api_key=settings.api_key)
    speech_to_text = DeepgramFluxSTTService(
        api_key=settings.deepgram_api_key,
        enable_eager_end_of_turn=True,
        settings=DeepgramFluxSTTService.Settings(
            min_confidence=0.3,
        ),
    )

    text_to_speech = DeepgramFluxTTSService(
        api_key=settings.deepgram_api_key,
        settings=DeepgramFluxTTSService.Settings(
            voice=settings.voice,
        ),
    )

    llm = GroqLLMService(
        api_key=settings.llm_api_key,
        settings=GroqLLMService.Settings(
            model=settings.model_name
        ),
    )

    # text_to_speech = GroqTTSService(
    #     api_key=settings.api_key,
    #     settings=GroqTTSService.Settings(
    #         voice=settings.voice
    #     ),
    # )

    llm_context = LLMContext(
        [
            {
                "role": "system", 
                "content": SYSTEM_PROMPT
            }
        ]
    )

    context_pair = LLMContextAggregatorPair(llm_context)

    pipeline = Pipeline(
        [
            transport.input(),
            vad,
            speech_to_text,
            context_pair.user(),
            llm,
            text_to_speech,
            transport.output(),
            context_pair.assistant(),
        ]
    )

    worker = PipelineWorker(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=8000,
            audio_out_sample_rate=8000,
        ),
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("Exotel WebSocket connected")


    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Exotel call disconnected. Stopping voice pipeline...")
        await worker.cancel()
        logger.info("Voice pipeline stopped")

    runner = WorkerRunner()

    await runner.add_workers(worker)

    logger.info(
        "Starting voice pipeline for call: %s",
        call_data["call_id"],
    )

    greeting = (
        f"Hello {customer.name}! How can I help you today?"
        if customer and customer.name
        else "Hello! How can I help you today?"
    )

    await worker.queue_frame(TTSSpeakFrame(greeting))

    await runner.run()