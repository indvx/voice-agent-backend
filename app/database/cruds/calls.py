from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models.calls import Calls
from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider


def create_call(
    db: Session,
    customer_id: uuid.UUID,
    call_sid: str,
    from_number: str,
    to_number: str,
    call_direction: CallDirection = CallDirection.INBOUND,
    call_status: CallStatus = CallStatus.INITIATED,
    telephony: TelephonyProvider = TelephonyProvider.EXOTEL,
    purpose: Optional[str] = None,
    recording_url: Optional[str] = None,
) -> Calls:

    call = Calls(
        customer_id=customer_id,
        call_sid=call_sid,
        telephony=telephony,
        from_number=from_number,
        to_number=to_number,
        call_direction=call_direction,
        call_status=call_status,
        purpose=purpose,
        recording_url=recording_url,
        start_time=datetime.now(timezone.utc),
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
    return db.query(Calls).filter(Calls.id == call_id).first()


def get_call_by_sid(db: Session, call_sid: str) -> Optional[Calls]:
    return db.query(Calls).filter(Calls.call_sid == call_sid).first()


def get_all_calls(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    search: Optional[str] = None,
    call_status: Optional[CallStatus] = None,
    call_direction: Optional[CallDirection] = None,
    customer_id: Optional[uuid.UUID] = None,
    telephony: Optional[TelephonyProvider] = None,
) -> list[Calls]:
    # Cap pagination to prevent overly large result sets
    if skip < 0:
        skip = 0
    if limit <= 0:
        limit = 50
    elif limit > 100:
        limit = 100

    query = db.query(Calls)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            Calls.call_sid.ilike(term)
            | Calls.from_number.ilike(term)
            | Calls.to_number.ilike(term)
        )

    if call_status:
        query = query.filter(Calls.call_status == call_status)
    if call_direction:
        query = query.filter(Calls.call_direction == call_direction)
    if customer_id:
        query = query.filter(Calls.customer_id == customer_id)
    if telephony:
        query = query.filter(Calls.telephony == telephony)

    return query.order_by(Calls.created_at.desc()).offset(skip).limit(limit).all()


def update_call(db: Session, call: Calls) -> Calls:
    db.add(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(call)
    return call


def delete_call(db: Session, call: Calls) -> Calls:
    db.delete(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    return call


def get_calls_by_customer_id(db: Session, customer_id: uuid.UUID) -> list[Calls]:
    return (
        db.query(Calls)
        .filter(Calls.customer_id == customer_id)
        .order_by(Calls.created_at.desc())
        .all()
    )
