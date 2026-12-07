import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider
from app.schemas.calls import (
    CallResponse,
    CallTranscriptResponse,
    CreateCall,
    OutboundCallRequest,
    UpdateCall,
    UpdateCallPurpose,
)
from app.services.call_service import CallService
from app.services.recording_service import RecordingService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/calls",
    tags=["Calls"],
)


@router.post(
    "/",
    response_model=CallResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create call record",
)
def create_call(
    call_in: CreateCall,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.create_call(
        customer_id=call_in.customer_id,
        call_sid=call_in.call_sid,
        from_number=call_in.from_number,
        to_number=call_in.to_number,
        call_direction=call_in.call_direction or CallDirection.INBOUND,
        call_status=call_in.call_status or CallStatus.INITIATED,
        telephony=call_in.telephony or TelephonyProvider.EXOTEL,
        purpose=call_in.purpose,
        recording_url=call_in.recording_url,
    )
    logger.info("Created call record %s via API", call.id)
    return call


@router.post(
    "/outbound",
    response_model=CallResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initiate outbound call",
)
async def initiate_outbound_call(
    call_in: OutboundCallRequest,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = await call_service.initiate_outbound_call(
        customer_id=call_in.customer_id,
        purpose=call_in.purpose,
    )
    logger.info("Initiated outbound call %s via API", call.id)
    return call


@router.get(
    "/",
    response_model=List[CallResponse],
    summary="List calls",
)
def list_calls(
    search: Optional[str] = Query(None, description="Search by call_sid, from_number, or to_number"),
    call_status: Optional[CallStatus] = Query(None, description="Filter by status"),
    call_direction: Optional[CallDirection] = Query(None, description="Filter by direction"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer ID"),
    telephony: Optional[TelephonyProvider] = Query(None, description="Filter by telephony provider"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Limit"),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * limit
    call_service = CallService(db)
    return call_service.get_all(
        skip=skip,
        limit=limit,
        search=search,
        status=call_status,
        direction=call_direction,
        customer_id=customer_id,
        telephony=telephony,
    )


@router.get(
    "/sid/{call_sid:str}",
    response_model=CallResponse,
    summary="Get call by SID",
)
def get_call_by_sid(
    call_sid: str,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_sid(call_sid)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with SID {call_sid} not found",
        )
    return call


@router.get(
    "/customer/{customer_id}",
    response_model=List[CallResponse],
    summary="Get all calls for a customer",
)
def get_calls_by_customer_id(
    customer_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    return call_service.get_calls_by_customer(customer_id)


@router.get(
    "/{call_id}",
    response_model=CallResponse,
    summary="Get call by ID",
)
def get_call(
    call_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_id(call_id)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id {call_id} not found",
        )
    return call


@router.get(
    "/{call_id}/transcript",
    response_model=CallTranscriptResponse,
    summary="Get call transcript and summary",
)
def get_call_transcript(
    call_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_id(call_id)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id {call_id} not found",
        )
    return CallTranscriptResponse(
        call_id=call.id,
        call_sid=call.call_sid,
        purpose=call.purpose,
        summary=call.summary,
        transcript=call.transcript or [],
    )


@router.get(
    "/{call_id}/recording",
    summary="Stream or download call recording",
    responses={
        200: {"content": {"audio/wav": {}}, "description": "WAV audio recording"},
        404: {"description": "Call or recording not found"},
    },
)
def get_call_recording(
    call_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_id(call_id)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id {call_id} not found",
        )

    recording_path = RecordingService().get_existing_path(call.id)
    if recording_path:
        return FileResponse(
            path=recording_path,
            media_type="audio/wav",
            filename=f"{call.id}.wav",
            content_disposition_type="inline",
        )

    if call.recording_url and not call.recording_url.rstrip("/").endswith(f"/calls/{call.id}/recording"):
        return RedirectResponse(url=call.recording_url)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Recording for call {call_id} not found",
    )


@router.post(
    "/{call_id}/summary",
    response_model=CallResponse,
    summary="Generate or regenerate call summary",
)
async def generate_call_summary(
    call_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    updated = await call_service.generate_and_save_summary(call_id)
    logger.info("Generated summary for call record %s", call_id)
    return updated


@router.patch(
    "/{call_id}",
    response_model=CallResponse,
    summary="Update call record",
)
def update_call(
    call_id: UUID,
    call_in: UpdateCall,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_id(call_id)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id {call_id} not found",
        )

    updated = call_service.update(call, call_in)
    logger.info("Updated call record %s", call_id)
    return updated


@router.patch(
    "/{call_id}/purpose",
    response_model=CallResponse,
    summary="Update call purpose",
)
def update_call_purpose(
    call_id: UUID,
    purpose_in: UpdateCallPurpose,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    updated = call_service.update_purpose(call_id=call_id, purpose=purpose_in.purpose)
    logger.info("Updated purpose for call record %s", call_id)
    return updated


@router.delete(
    "/{call_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete call record",
)
def delete_call(
    call_id: UUID,
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    call = call_service.get_by_id(call_id)
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id {call_id} not found",
        )

    call_service.delete(call)
    logger.info("Deleted call record %s", call_id)
    return None
