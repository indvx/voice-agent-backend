import asyncio
import io
import logging
import uuid
import wave
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit
from app.core.config import settings

logger = logging.getLogger(__name__)


class RecordingService:
    def __init__(
        self,
        base_dir: Optional[str | Path] = None,
        base_url: Optional[str] = None,
    ):
        self.base_dir = Path(base_dir or settings.recording_dir or "recordings").resolve()
        self.base_url = (base_url if base_url is not None else settings.base_url).rstrip("/")

    def _encode_wav(
        self,
        audio: bytes,
        sample_rate: int,
        num_channels: int,
    ) -> bytes:
        buffer = io.BytesIO()

        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(num_channels)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(audio)

        return buffer.getvalue()

    async def save_wav(
        self,
        call_id: uuid.UUID | str,
        audio: bytes,
        sample_rate: int,
        num_channels: int,
    ) -> Optional[str]:
        if not audio:
            return None

        wav_bytes = await asyncio.to_thread(
            self._encode_wav, audio, sample_rate, num_channels
        )

        path = self.base_dir / f"{call_id}.wav"
        await asyncio.to_thread(
            lambda: (
                path.parent.mkdir(parents=True, exist_ok=True),
                path.write_bytes(wav_bytes),
            )
        )

        logger.info("Recording saved locally: %s", path)
        return str(call_id)

    def get_path(self, call_id: uuid.UUID | str) -> Path:
        return self.base_dir / f"{call_id}.wav"

    def get_existing_path(self, call_id: uuid.UUID | str) -> Optional[Path]:
        path = self.get_path(call_id)
        return path if path.is_file() and path.stat().st_size > 0 else None

    def delete(self, call_id: uuid.UUID | str) -> None:

        self.get_path(call_id).unlink(missing_ok=True)
        logger.info("Recording deleted: %s", call_id)