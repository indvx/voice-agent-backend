from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider


class TranscriptEntry(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    timestamp: str
    interrupted: Optional[bool] = None


class Customer(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str
    preferred_language: Optional[str] = None
    contact_preference: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CreateCall(BaseModel):
    customer_id: UUID
    call_sid: str = Field(..., min_length=1, description="Telephony call SID")
    telephony: Optional[TelephonyProvider] = TelephonyProvider.EXOTEL
    from_number: str = Field(..., min_length=1, description="Caller phone number")
    to_number: str = Field(..., min_length=1, description="Destination phone number")
    call_direction: Optional[CallDirection] = CallDirection.INBOUND
    call_status: Optional[CallStatus] = CallStatus.INITIATED
    purpose: Optional[str] = Field(None, max_length=255, description="Optional purpose of the call")
    recording_url: Optional[str] = None


class OutboundCallRequest(BaseModel):
    customer_id: UUID = Field(..., description="Customer id")
    purpose: Optional[str] = Field(
        None,
        max_length=255,
        description="Optional reason for the outbound call",
    )


class UpdateCall(BaseModel):
    call_status: Optional[CallStatus] = None
    end_time: Optional[datetime] = None
    duration: Optional[int] = Field(None, ge=0, description="Call duration in seconds")
    purpose: Optional[str] = Field(None, max_length=255, description="Call purpose or reason")
    recording_url: Optional[str] = None


class UpdateCallPurpose(BaseModel):
    purpose: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Concise summary of the caller's reason for calling",
    )


class Call(BaseModel):
    id: UUID
    customer_id: UUID
    call_sid: str
    telephony: TelephonyProvider = TelephonyProvider.EXOTEL
    call_direction: CallDirection
    from_number: str
    to_number: str
    call_status: CallStatus
    purpose: Optional[str] = None
    transcript: Optional[List[TranscriptEntry]] = None
    summary: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    recording_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CallResponse(Call):
    customer: Optional[Customer] = None


class CallTranscriptResponse(BaseModel):
    call_id: UUID
    call_sid: str
    purpose: Optional[str] = None
    summary: Optional[str] = None
    transcript: List[TranscriptEntry] = []

    model_config = ConfigDict(from_attributes=True)
