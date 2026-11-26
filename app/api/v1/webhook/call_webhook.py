import logging
from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.enumeration.calls import TelephonyProvider
from app.integrations.telephony.normalizer import (
    normalize_call_status,
    parse_call_duration,
)
from app.services.call_service import CallService

router = APIRouter(
    prefix="/webhooks/call",
    tags=["Webhooks"],
)

logger = logging.getLogger(__name__)


@router.get("/status/{provider:str}")
async def handle_call_status_webhook(
    provider: TelephonyProvider,
    request: Request,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)

    logger.info("Received call-status webhook from provider: %s", provider.value)
    params = request.query_params
    logger.info("Params: %s", dict(params))

    call_sid = params.get("CallSid")
    raw_status = params.get("Stream[Status]")
    raw_duration = params.get("Stream[Duration]")
    recording_url = params.get("Stream[RecordingUrl]")

    logger.info(
        "Call SID: %s | Status: %s | Duration: %s | Recording: %s",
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

    call = call_service.handle_call_end(
        call_sid=call_sid,
        status=normalized_status,
        duration=parsed_duration,
        recording_url=recording_url,
    )

    logger.info("Call finalized: %s", call.id if call else "not found")
    return {"success": True}