from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.models.calls import Calls
from enumeration.calls import CallDirection, CallStatus, Telephony


def create_call(
    db: Session,
    customer_id: uuid.UUID,
    call_sid: str,
    from_number: str,
    to_number: str,
    call_direction: CallDirection = CallDirection.INBOUND,
    call_status: CallStatus = CallStatus.CONNECTED,
    telephony: Telephony = Telephony.EXOTEL,
) -> Calls:
    """Create a new call record."""
    call = Calls(
        customer_id=customer_id,
        call_sid=call_sid,
        telephony=telephony,
        from_number=from_number,
        to_number=to_number,
        call_direction=call_direction,
        call_status=call_status,
        start_time=datetime.utcnow(),
    )
    db.add(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(call)
    return call


def get_call_by_id(db: Session, call_id: uuid.UUID) -> Optional[Calls]:
    """Fetch a call record by its primary key ID."""
    return db.query(Calls).filter(Calls.id == call_id).first()


def get_call_by_sid(db: Session, call_sid: str) -> Optional[Calls]:
    """Fetch a call record by Exotel call SID."""
    return db.query(Calls).filter(Calls.call_sid == call_sid).first()


def get_all_calls(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    call_status: Optional[CallStatus] = None,
    call_direction: Optional[CallDirection] = None,
    customer_id: Optional[uuid.UUID] = None,
    telephony: Optional[Telephony] = None,
) -> list[Calls]:
    """Fetch calls with pagination and optional filters."""
    if skip < 0:
        skip = 0
    if limit <= 0:
        limit = 50
    elif limit > 100:
        limit = 100

    query = db.query(Calls)
    if call_status:
        query = query.filter(Calls.call_status == call_status)
    if call_direction:
        query = query.filter(Calls.call_direction == call_direction)
    if customer_id:
        query = query.filter(Calls.customer_id == customer_id)
    if telephony:
        query = query.filter(Calls.telephony == telephony)
    return query.order_by(Calls.created_at.desc()).offset(skip).limit(limit).all()


def end_call(
    db: Session,
    call_sid: str,
    call_status: CallStatus = CallStatus.COMPLETED,
) -> Optional[Calls]:
    """Mark a call as ended and calculate duration."""
    call = get_call_by_sid(db, call_sid)
    if not call:
        return None

    end_time = datetime.utcnow()
    call.end_time = end_time
    call.call_status = call_status
    if call.start_time:
        call.duration = max(0, int((end_time - call.start_time).total_seconds()))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(call)
    return call


def update_call(db: Session, call: Calls) -> Calls:
    """Update call record."""
    db.add(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(call)
    return call


def delete_call(db: Session, call: Calls) -> Calls:
    """Delete call record."""
    db.delete(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    return call


def get_calls_by_customer_id(db: Session, customer_id: uuid.UUID) -> list[Calls]:
    """Get all calls associated with a customer."""
    return (
        db.query(Calls)
        .filter(Calls.customer_id == customer_id)
        .order_by(Calls.created_at.desc())
        .all()
    )
