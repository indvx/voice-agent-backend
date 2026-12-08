import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional
from app.core.config import settings
import boto3
from botocore.config import Config

logger = logging.getLogger(__name__)


class RecordingService:
    def __init__(
        self
    ):
        self.main_dir = settings.recording_dir
        self.base_dir = Path(self.main_dir).resolve()
        self.bucket = settings.s3_bucket_name
        s3_config = {"signature_version": "s3v4"}
        if settings.s3_force_path_style:
            s3_config["s3"] = {"addressing_style": "path"}

        client_kwargs = {
            "service_name": "s3",
            "region_name": settings.aws_region,
            "config": Config(**s3_config),
        }

        if settings.aws_endpoint_url_s3:
            client_kwargs["endpoint_url"] = settings.aws_endpoint_url_s3
        if settings.aws_access_key_id:
            client_kwargs["aws_access_key_id"] = settings.aws_access_key_id
        if settings.aws_secret_access_key:
            client_kwargs["aws_secret_access_key"] = settings.aws_secret_access_key

        self.client = boto3.client(**client_kwargs)
    
    @property
    def s3_is_enabled(self) -> bool:
        return bool(settings.aws_endpoint_url_s3 and settings.aws_access_key_id and settings.aws_secret_access_key)

    async def save_wav(
        self,
        call_id: uuid.UUID | str,
        wav_data:bytes

    ) -> Optional[str]:
        if not wav_data:
            return None
        
        if self.s3_is_enabled:
            key = f"{self.main_dir}/{call_id}.wav"
            self.upload_file_s3(wav_data, key)
            return key
        
        path = self.base_dir / f"{call_id}.wav"
        await asyncio.to_thread(
            lambda: (
                path.parent.mkdir(parents=True, exist_ok=True),
                path.write_bytes(wav_data),
            )
        )

        logger.info("Recording saved locally: %s", path)
        return str(call_id)
    
    def upload_file_s3(self, body: bytes, key: str, content_type: Optional[str] = None) -> str:
        put_kwargs = {
            "Bucket": self.bucket,
            "Key": key,
            "Body": body,
        }
        if content_type:
            put_kwargs["ContentType"] = content_type

        self.client.put_object(**put_kwargs)
        logger.info(f"Uploaded file to S3: bucket={self.bucket}, key={key}")
        return key
    
    def get_presigned_url_s3(self, key: str, expires_in: int = 3600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
        )
    
    def delete_file_s3(self, key: str) -> bool:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
            logger.info(f"Deleted file from S3: bucket={self.bucket}, key={key}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete S3 object {key}: {str(e)}")
            return False


    def get_path(self, call_id: uuid.UUID | str) -> Path:
        return self.base_dir / f"{call_id}.wav"

    def get_existing_path(self, call_id: uuid.UUID | str) -> Optional[Path]:
        path = self.get_path(call_id)
        return path if path.is_file() and path.stat().st_size > 0 else None

    def delete(self, call_id: uuid.UUID | str) -> None:
        if self.s3_is_enabled:
            key = f"{self.main_dir}/{call_id}.wav"
            self.delete_file_s3(key)
            return
        self.get_path(call_id).unlink(missing_ok=True)
        logger.info("Recording deleted: %s", call_id)