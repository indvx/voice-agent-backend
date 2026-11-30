from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.calls import Call


class CreateCustomer(BaseModel):
    phone_number: str = Field(..., min_length=1, description="Customer phone number")
    name: Optional[str] = None
    email: Optional[str] = None


class UpdateCustomer(BaseModel):
    phone_number: Optional[str] = Field(None, min_length=1, description="Customer phone number")
    name: Optional[str] = None
    email: Optional[str] = None

class CustomerResponse(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class CustomerWithCallResponse(BaseModel):
    id: UUID
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    calls: List[Call] = []

    model_config = ConfigDict(from_attributes=True)
