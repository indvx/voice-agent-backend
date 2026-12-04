from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.enumeration.customers import ContactPreference
from app.schemas.calls import Call


class CreateCustomer(BaseModel):
    phone_number: str = Field(..., min_length=1, description="Customer phone number")
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    preferred_language: Optional[str] = Field(
        None,
        max_length=50,
        description="Customer preferred language (e.g. English, Hindi, en, hi)",
    )
    contact_preference: Optional[ContactPreference] = Field(
        None,
        description="Preferred way to connect after a call (call, email, sms)",
    )


class UpdateCustomer(BaseModel):
    phone_number: Optional[str] = Field(None, min_length=1, description="Customer phone number")
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    preferred_language: Optional[str] = Field(
        None,
        min_length=1,
        max_length=50,
        description="Customer preferred language (e.g. English, Hindi, en, hi)",
    )
    contact_preference: Optional[ContactPreference] = Field(
        None,
        description="Preferred way to connect after a call (call, email, sms)",
    )


class CustomerResponse(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str
    preferred_language: Optional[str] = None
    contact_preference: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class CustomerWithCallResponse(CustomerResponse):
    calls: List[Call] = []
