from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from schemas.calls import Call


class CreateCustomer(BaseModel):
    phone_number: str = Field(..., description="Customer phone number (unique)")
    name: Optional[str] = Field(None, description="Customer full name")
    email: Optional[str] = Field(None, description="Customer email address")


class UpdateCustomer(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None


class CustomerResponse(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    calls: List[Call] = []

    model_config = ConfigDict(from_attributes=True)
