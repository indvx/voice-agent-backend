import logging


logger = logging.getLogger(__name__)


class VoiceEventHandlers:

    def register(self, transport, worker):

        @transport.event_handler("on_client_connected")
        async def on_client_connected(transport, client):
            logger.info("Exotel WebSocket connected")

        @transport.event_handler("on_client_disconnected")
        async def on_client_disconnected(transport, client):
            logger.info("Exotel call disconnected. Stopping voice pipeline...")
            # Cancel active pipeline tasks when caller hangs up
            await worker.cancel()
            logger.info("Voice pipeline stopped")