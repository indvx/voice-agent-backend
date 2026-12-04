from datetime import datetime, timezone
import uuid

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider


class Calls(Base):
    __tablename__ = "calls"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    call_sid = Column(String, nullable=False, unique=True, index=True)
    # Store enum values as lowercase strings in the database
    telephony = Column(
        Enum(TelephonyProvider, name="telephony", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=TelephonyProvider.EXOTEL,
        server_default=TelephonyProvider.EXOTEL.value,
    )
    call_direction = Column(
        Enum(CallDirection, name="call_direction", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=CallDirection.INBOUND,
    )
    from_number = Column(String, nullable=False)
    to_number = Column(String, nullable=False)
    call_status = Column(
        Enum(CallStatus, name="call_status", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=CallStatus.INITIATED,
    )
    purpose = Column(String, nullable=True)
    transcript = Column(JSON, nullable=True)
    summary = Column(Text, nullable=True)
    start_time = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    end_time = Column(DateTime(timezone=True), nullable=True)
    duration = Column(Integer, nullable=True)
    recording_url = Column(String, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    customer = relationship("Customer", back_populates="calls")
