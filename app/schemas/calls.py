from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider


class Customer(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str

    model_config = ConfigDict(from_attributes=True)


class CreateCall(BaseModel):
    customer_id: UUID
    call_sid: str = Field(..., min_length=1, description="Telephony call SID")
    telephony: Optional[TelephonyProvider] = TelephonyProvider.EXOTEL
    from_number: str = Field(..., min_length=1, description="Caller phone number")
    to_number: str = Field(..., min_length=1, description="Destination phone number")
    call_direction: Optional[CallDirection] = CallDirection.INBOUND
    call_status: Optional[CallStatus] = CallStatus.INITIATED
    recording_url: Optional[str] = None


class OutboundCallRequest(BaseModel):
    customer_id: Optional[UUID] = Field(..., description="Customer id")
    purpose: Optional[str] = Field(
        None,
        max_length=255,
        description="Optional reason for the outbound call",
    )

class UpdateCall(BaseModel):
    call_status: Optional[CallStatus] = None
    end_time: Optional[datetime] = None
    duration: Optional[int] = Field(None, ge=0, description="Call duration in seconds")
    recording_url: Optional[str] = None


class Call(BaseModel):
    id: UUID
    customer_id: UUID
    call_sid: str
    telephony: TelephonyProvider = TelephonyProvider.EXOTEL
    call_direction: CallDirection
    from_number: str
    to_number: str
    call_status: CallStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    recording_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CallResponse(Call):
    customer: Optional[Customer] = None
