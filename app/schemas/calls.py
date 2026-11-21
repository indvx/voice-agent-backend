from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from enumeration.calls import CallDirection, CallStatus, Telephony


class Customer(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str

    model_config = ConfigDict(from_attributes=True)


class CreateCall(BaseModel):
    customer_id: UUID
    call_sid: str
    telephony: Optional[Telephony] = Telephony.EXOTEL
    from_number: str
    to_number: str
    call_direction: Optional[CallDirection] = CallDirection.INBOUND
    call_status: Optional[CallStatus] = CallStatus.INITIATED


class UpdateCall(BaseModel):
    call_status: Optional[CallStatus] = None
    end_time: Optional[datetime] = None
    duration: Optional[int] = None


class Call(BaseModel):
    id: UUID
    customer_id: UUID
    call_sid: str
    telephony: Telephony = Telephony.EXOTEL
    call_direction: CallDirection
    from_number: str
    to_number: str
    call_status: CallStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class CallResponse(Call):
    customer: Optional[Customer] = None
