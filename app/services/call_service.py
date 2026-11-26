from datetime import datetime, timedelta, timezone
import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.database.cruds import calls as call_crud
from app.database.models.calls import Calls
from app.database.models.customers import Customer
from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider
from app.services.customer_service import CustomerService

logger = logging.getLogger(__name__)


class CallService:
    def __init__(self, db: Session):
        self.db = db
        self.customer_service = CustomerService(db)

    def create_call(
        self,
        customer_id: uuid.UUID,
        call_sid: str,
        from_number: str,
        to_number: str,
        call_direction: CallDirection = CallDirection.INBOUND,
        call_status: CallStatus = CallStatus.CONNECTED,
        telephony: TelephonyProvider = TelephonyProvider.EXOTEL,
        recording_url: Optional[str] = None,
    ) -> Calls:
        call_sid = call_sid.strip() if call_sid else ""
        from_number = from_number.strip() if from_number else ""
        to_number = to_number.strip() if to_number else ""
        if not call_sid:
            raise ValueError("call_sid cannot be empty")
        if not from_number:
            raise ValueError("from_number cannot be empty")
        if not to_number:
            raise ValueError("to_number cannot be empty")

        if not self.customer_service.get_by_id(customer_id):
            raise ResourceNotFoundError(f"Customer with id {customer_id} not found")

        if self.get_by_sid(call_sid):
            raise ResourceConflictError(f"Call with SID {call_sid} already exists")

        return call_crud.create_call(
            db=self.db,
            customer_id=customer_id,
            call_sid=call_sid,
            from_number=from_number,
            to_number=to_number,
            call_direction=call_direction,
            call_status=call_status,
            telephony=telephony,
            recording_url=recording_url,
        )

    def get_by_id(self, call_id: uuid.UUID) -> Optional[Calls]:
        return call_crud.get_call_by_id(self.db, call_id)

    def get_by_sid(self, call_sid: str) -> Optional[Calls]:
        return call_crud.get_call_by_sid(self.db, call_sid)

    def get_all(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        status: Optional[CallStatus] = None,
        direction: Optional[CallDirection] = None,
        customer_id: Optional[uuid.UUID] = None,
        telephony: Optional[TelephonyProvider] = None,
    ) -> list[Calls]:
        return call_crud.get_all_calls(
            db=self.db,
            skip=skip,
            limit=limit,
            search=search,
            call_status=status,
            call_direction=direction,
            customer_id=customer_id,
            telephony=telephony,
        )

    def update(self, call: Calls) -> Calls:
        return call_crud.update_call(self.db, call)

    def delete(self, call: Calls) -> Calls:
        return call_crud.delete_call(self.db, call)

    def get_calls_by_customer(self, customer_id: uuid.UUID) -> list[Calls]:
        if not self.customer_service.get_by_id(customer_id):
            raise ResourceNotFoundError(f"Customer with id {customer_id} not found")
        return call_crud.get_calls_by_customer_id(self.db, customer_id)

    # Link caller to a customer record and initialize call tracking
    def handle_call_start(self, call_data: dict, telephony: TelephonyProvider = TelephonyProvider.EXOTEL) -> tuple[Customer, Calls]:
        from_number = (call_data.get("from") or call_data.get("from_number") or "").strip()
        to_number = (call_data.get("to") or call_data.get("to_number") or "").strip()
        call_sid = (call_data.get("call_id") or call_data.get("call_sid") or "").strip()
        # Fall back to placeholder values if webhook data is missing
        if not from_number:
            from_number = "anonymous"
        if not to_number:
            to_number = "unknown"
        if not call_sid:
            call_sid = f"call_{uuid.uuid4().hex[:16]}"
        # Parse telephony provider string into enum, defaulting to Exotel
        raw_provider = call_data.get("telephony")
        if raw_provider and isinstance(raw_provider, str):
            try:
                provider = TelephonyProvider(raw_provider.lower())
            except ValueError:
                provider = telephony
        elif isinstance(raw_provider, TelephonyProvider):
            provider = raw_provider
        else:
            provider = telephony

        customer, _ = self.customer_service.get_or_create_by_phone(phone_number=from_number)

        call = self.get_by_sid(call_sid)
        if not call:
            call = self.create_call(
                customer_id=customer.id,
                call_sid=call_sid,
                from_number=from_number,
                to_number=to_number,
                call_direction=CallDirection.INBOUND,
                call_status=CallStatus.CONNECTED,
                telephony=provider,
            )
            logger.info("Created call record id=%s for call_sid=%s (telephony=%s)", call.id, call_sid, provider)

        return customer, call

    def handle_call_end(
        self,
        call_sid: str,
        status: Optional[CallStatus] = None,
        duration: Optional[int] = None,
        recording_url: Optional[str] = None,
    ) -> Optional[Calls]:
        call = self.get_by_sid(call_sid)
        if not call:
            raise ResourceNotFoundError(f"Call with SID {call_sid} not found")

        if status is not None:
            call.call_status = status

        if duration is not None:
            call.duration = duration
            call.end_time = call.start_time + timedelta(seconds=duration)
        elif call.end_time is None:
            call.end_time = datetime.now(timezone.utc)

        if recording_url and recording_url.strip():
            call.recording_url = recording_url.strip()

        return self.update(call)