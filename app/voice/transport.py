from pipecat.serializers.exotel import ExotelFrameSerializer
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketTransport,
    FastAPIWebsocketParams,
)

from pipecat.serializers.protobuf import ProtobufFrameSerializer


class VoiceTransport:

    def __init__(self, websocket, call_data, transport_type: str = "exotel"):
        self.websocket = websocket
        self.call_data = call_data
        self.transport_type = transport_type

    def create(self):
        if self.transport_type == "local":
            serializer = ProtobufFrameSerializer()
        else:
            stream_sid = self.call_data.get("stream_id") or self.call_data.get("stream_sid")
            call_sid = self.call_data.get("call_id") or self.call_data.get("call_sid")
            if not stream_sid or not call_sid:
                raise ValueError("Missing stream_id or call_id in Exotel WebSocket handshake")
            serializer = ExotelFrameSerializer(
                stream_sid=stream_sid,
                call_sid=call_sid,
            )

        return FastAPIWebsocketTransport(
            websocket=self.websocket,
            params=FastAPIWebsocketParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                add_wav_header=False,
                serializer=serializer,
            ),
        )