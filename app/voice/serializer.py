import json

from pipecat.frames.frames import *
from pipecat.serializers.base_serializer import FrameSerializer


class LocalBrowserSerializer(FrameSerializer):

    class InputParams(FrameSerializer.InputParams):
        audio_in_sample_rate: int = 16000
        audio_out_sample_rate: int = 16000

    async def serialize(self, frame):
        if isinstance(frame, InterruptionFrame):
            await self._reset_audio_out()
            return '{"event": "clear"}'

        if isinstance(frame, AudioRawFrame):
            return await self._resample_audio_out(frame)

        events = {
            UserStartedSpeakingFrame: "user_speaking",
            UserStoppedSpeakingFrame: "user_idle",
            BotStartedSpeakingFrame: "bot_speaking",
            BotStoppedSpeakingFrame: "bot_idle",
        }

        if event := events.get(type(frame)):
            return json.dumps({"event": event})

        if isinstance(frame, (OutputTransportMessageFrame, OutputTransportMessageUrgentFrame)):
            return None if self.should_ignore_frame(frame) else json.dumps(frame.message)

    async def deserialize(self, data):
        if not isinstance(data, bytes) or not data:
            return None

        audio = await self._resample_audio_in(data)

        return InputAudioRawFrame(
            audio=audio,
            num_channels=1,
            sample_rate=self._sample_rate,
        ) if audio else None
