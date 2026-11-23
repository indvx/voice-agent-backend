import logging
from fastapi import APIRouter, Request

router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"],
)

logger = logging.getLogger(__name__)

@router.get("/exotel/call-status")
async def exotel_call_status(request: Request):
    logger.info("Received call-status webhook")
    params = request.query_params
    logger.info("Params: %s", params)

    call_sid = params.get("CallSid")
    status = params.get("Stream[Status]")
    duration = params.get("Stream[Duration]")
    recording_url = params.get("Stream[RecordingUrl]")

    call = call_service.handle_call_end(
        call_sid, 
        status=status,
        duration=duration,
        recording_url=recording_url
    )
    logger.info("Call updated: %s", call)
    return {"success": True}
