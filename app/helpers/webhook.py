import logging
from typing import Any, Mapping

from fastapi import Request
from sqlalchemy.orm import Session

from app.enumeration.calls import TelephonyProvider
from app.integrations.telephony.normalizer import (
    normalize_call_status,
    parse_call_duration,
)
from app.services.call_service import CallService

logger = logging.getLogger(__name__)


async def extract_webhook_params(request: Request) -> Mapping[str, Any]:
    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        body = await request.json()
        return body if isinstance(body, Mapping) else {}
    return dict(await request.form())


def finalize_call_from_params(
    provider: TelephonyProvider,
    params: Mapping[str, Any],
    db: Session,
) -> dict[str, Any]:
    call_sid = params.get("CallSid") or params.get("call_sid")
    raw_status = (
        params.get("Stream[Status]")
        or params.get("Status")
        or params.get("CallStatus")
    )
    raw_duration = (
        params.get("Stream[Duration]")
        or params.get("ConversationDuration")
        or params.get("DialCallDuration")
        or params.get("Duration")
    )
    recording_url = params.get("Stream[RecordingUrl]") or params.get("RecordingUrl")

    logger.info(
        "Webhook (%s) CallSid=%s Status=%s Duration=%s Recording=%s",
        provider.value,
        call_sid,
        raw_status,
        raw_duration,
        recording_url,
    )

    if not call_sid:
        logger.warning("Webhook received with no CallSid — ignoring")
        return {"success": False, "error": "Missing CallSid"}

    normalized_status = normalize_call_status(provider, raw_status)
    parsed_duration = parse_call_duration(raw_duration)

    call_service = CallService(db)
    call = call_service.handle_call_end(
        call_sid=call_sid,
        status=normalized_status,
        duration=parsed_duration,
        recording_url=recording_url,
    )

    logger.info("Call finalized: %s", call.id if call else "not found")
    return {"success": True}
