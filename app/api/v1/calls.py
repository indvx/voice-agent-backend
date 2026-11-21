import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from core.database import get_db
from enumeration.calls import CallDirection, CallStatus, Telephony
from schemas.calls import CallResponse, CreateCall, UpdateCall
from services.call_service import CallService
from services.customer_service import CustomerService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/calls",
    tags=["Calls"],
    responses={
        404: {"description": "Call not found"},
    },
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
    customer_service = CustomerService(db)
    customer = customer_service.get_by_id(call_in.customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {call_in.customer_id} not found",
        )

    call_service = CallService(db)
    existing_call = call_service.get_by_sid(call_in.call_sid)
    if existing_call:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Call with SID {call_in.call_sid} already exists",
        )

    call = call_service.create_call(
        customer_id=call_in.customer_id,
        call_sid=call_in.call_sid,
        from_number=call_in.from_number,
        to_number=call_in.to_number,
        call_direction=call_in.call_direction or CallDirection.INBOUND,
        call_status=call_in.call_status or CallStatus.INITIATED,
        telephony=call_in.telephony or Telephony.EXOTEL,
    )
    logger.info("Created call record %s via API", call.id)
    return call


@router.get(
    "/",
    response_model=List[CallResponse],
    summary="List calls",
)
def list_calls(
    skip: int = Query(0, ge=0, description="Offset"),
    limit: int = Query(50, ge=1, le=100, description="Limit"),
    call_status: Optional[CallStatus] = Query(None, description="Filter by status"),
    call_direction: Optional[CallDirection] = Query(None, description="Filter by direction"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer ID"),
    telephony: Optional[Telephony] = Query(None, description="Filter by telephony provider"),
    db: Session = Depends(get_db),
):
    call_service = CallService(db)
    return call_service.get_all(
        skip=skip,
        limit=limit,
        status=call_status,
        direction=call_direction,
        customer_id=customer_id,
        telephony=telephony,
    )


@router.get(
    "/sid/{call_sid:str}",
    response_model=CallResponse,
    summary="Get call by Exotel SID",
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
    "/customer/{customer_id:str}",
    response_model=List[CallResponse],
    summary="Get all calls for a customer",
)
def get_calls_by_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.get_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found",
        )

    call_service = CallService(db)
    return call_service.get_calls_by_customer(customer_id)


@router.get(
    "/{call_id:str}",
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


@router.patch(
    "/{call_id:str}",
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

    if call_in.call_status is not None:
        call.call_status = call_in.call_status
    if call_in.end_time is not None:
        call.end_time = call_in.end_time
    if call_in.duration is not None:
        call.duration = call_in.duration

    updated = call_service.update(call)
    logger.info("Updated call record %s", call_id)
    return updated

@router.delete(
    "/{call_id:str}",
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