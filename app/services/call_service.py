import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from database.cruds import calls as call_crud
from database.models.calls import Calls
from database.models.customers import Customer
from enumeration.calls import CallDirection, CallStatus
from services.customer_service import CustomerService

logger = logging.getLogger(__name__)


class CallService:
    def __init__(self, db: Session):
        self.db = db
        self.customer_service = CustomerService(db)

    def __del__(self):
        self.db.close()

    def create_call(
        self,
        customer_id: uuid.UUID,
        exotel_call_sid: str,
        from_number: str,
        to_number: str,
        call_direction: CallDirection = CallDirection.INBOUND,
        call_status: CallStatus = CallStatus.CONNECTED,
    ) -> Calls:
        return call_crud.create_call(
            db=self.db,
            customer_id=customer_id,
            exotel_call_sid=exotel_call_sid,
            from_number=from_number,
            to_number=to_number,
            call_direction=call_direction,
            call_status=call_status,
        )

    def get_by_sid(self, exotel_call_sid: str) -> Optional[Calls]:
        return call_crud.get_call_by_sid(self.db, exotel_call_sid)

    def end_call(
        self,
        exotel_call_sid: str,
        call_status: CallStatus = CallStatus.COMPLETED,
    ) -> Optional[Calls]:
        return call_crud.end_call(
            db=self.db,
            exotel_call_sid=exotel_call_sid,
            call_status=call_status,
        )

    def get_calls_by_customer(self, customer_id: uuid.UUID) -> list[Calls]:
        return call_crud.get_calls_by_customer_id(self.db, customer_id)

    # Resolve caller to a customer and register the incoming call.
    def handle_call_start(self, call_data: dict) -> tuple[Customer, Calls]:
        from_number = call_data.get("from") or call_data.get("from_number") or ""
        to_number = call_data.get("to") or call_data.get("to_number") or ""
        call_sid = call_data.get("call_id") or call_data.get("call_sid") or ""

        customer, _ = self.customer_service.get_or_create_by_phone(phone_number=from_number)

        call = self.get_by_sid(call_sid)
        if not call:
            call = self.create_call(
                customer_id=customer.id,
                exotel_call_sid=call_sid,
                from_number=from_number,
                to_number=to_number,
                call_direction=CallDirection.INBOUND,
                call_status=CallStatus.CONNECTED,
            )
            logger.info("Created call record id=%s for call_sid=%s", call.id, call_sid)

        return customer, call
    
    # Finalize call duration and status.
    def handle_call_end(
        self,
        call_sid: str,
        status: CallStatus = CallStatus.COMPLETED,
    ) -> Optional[Calls]:
        call = self.end_call(call_sid, call_status=status)
        if call:
            status_val = (
                call.call_status.value
                if hasattr(call.call_status, "value")
                else call.call_status
            )
            logger.info(
                "Finalized call sid=%s, duration=%ss, status=%s",
                call_sid,
                call.duration,
                status_val,
            )
        return call
