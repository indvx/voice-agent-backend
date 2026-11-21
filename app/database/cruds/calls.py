from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from database.models.calls import Calls
from enumeration.calls import CallDirection, CallStatus

# Create a new call record.
def create_call(
    db: Session,
    customer_id: uuid.UUID,
    exotel_call_sid: str,
    from_number: str,
    to_number: str,
    call_direction: CallDirection = CallDirection.INBOUND,
    call_status: CallStatus = CallStatus.CONNECTED,
) -> Calls:
    call = Calls(
        customer_id=customer_id,
        exotel_call_sid=exotel_call_sid,
        from_number=from_number,
        to_number=to_number,
        call_direction=call_direction,
        call_status=call_status,
        start_time=datetime.utcnow(),
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    return call

# Fetch a call record by Exotel call SID.
def get_call_by_sid(
    db: Session,
    exotel_call_sid: str
) -> Optional[Calls]:
    return db.query(Calls).filter(Calls.exotel_call_sid == exotel_call_sid).first()

# Mark a call as ended and calculate duration.
def end_call(
    db: Session,
    exotel_call_sid: str,
    call_status: CallStatus = CallStatus.COMPLETED,
) -> Optional[Calls]:
    call = get_call_by_sid(db, exotel_call_sid)
    if not call:
        return None

    end_time = datetime.utcnow()
    call.end_time = end_time
    call.call_status = call_status
    if call.start_time:
        call.duration = max(0, int((end_time - call.start_time).total_seconds()))

    db.commit()
    db.refresh(call)
    return call

# Get all calls associated with a customer.
def get_calls_by_customer_id(
    db: Session,
    customer_id: uuid.UUID
) -> list[Calls]:
    return (
        db.query(Calls)
        .filter(Calls.customer_id == customer_id)
        .order_by(Calls.created_at.desc())
        .all()
    )
