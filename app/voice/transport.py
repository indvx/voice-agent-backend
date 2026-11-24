from pipecat.serializers.exotel import ExotelFrameSerializer
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketTransport,
    FastAPIWebsocketParams,
)


class VoiceTransport:

    def __init__(self, websocket, call_data):
        self.websocket = websocket
        self.call_data = call_data

    def create(self):
        serializer = ExotelFrameSerializer(
            stream_sid=self.call_data["stream_id"],
            call_sid=self.call_data["call_id"],
        )

        # Exotel streams expect raw PCM frames without WAV headers
        return FastAPIWebsocketTransport(
            websocket=self.websocket,
            params=FastAPIWebsocketParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                add_wav_header=False,
                serializer=serializer,
            ),
        )