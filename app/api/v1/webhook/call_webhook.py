import logging
from fastapi import APIRouter, Request, Depends
from app.services.call_service import CallService
from app.enumeration.calls import TelephonyProvider
from app.core.database import get_db
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/webhooks/call",
    tags=["Webhooks"],
)

logger = logging.getLogger(__name__)

@router.get("/status/{provider:str}")
async def get_call_status(
    provider: TelephonyProvider,
    request: Request,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)

    # Exotel sends call metrics via GET query parameters
    logger.info("Received call-status webhook")
    params = request.query_params
    logger.info("Params: %s", params)

    call_sid = params.get("CallSid")
    status = params.get("Stream[Status]")
    duration = params.get("Stream[Duration]")
    recording_url = params.get("Stream[RecordingUrl]")
    
    logger.info("Call SID: %s", call_sid)
    logger.info("Status: %s", status)
    logger.info("Duration: %s", duration)
    logger.info("Recording URL: %s", recording_url)

    call = call_service.handle_call_end(
        call_sid, 
        status=status,
        duration=duration,
        recording_url=recording_url,
    )
    logger.info("Call updated: %s", call)
    return {"success": True}