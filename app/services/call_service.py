from datetime import datetime, timedelta, timezone
import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.database.cruds import calls as call_crud
from app.database.models.calls import Calls
from app.database.models.customers import Customer
from app.enumeration.calls import CallDirection, CallStatus, TelephonyProvider
from app.integrations.telephony.exotel import clean_phone_number, initiate_exotel_call
from app.services.customer_service import CustomerService
from app.services.recording_service import RecordingService
from app.services.summary_service import CallSummaryService
from app.services.utility_service import UtilityService
logger = logging.getLogger(__name__)


class CallService:
    def __init__(self, db: Session):
        self.db = db
        self.customer_service = CustomerService(db)
        self.utility_service = UtilityService()
        self.summary_service = CallSummaryService()
        self.recording_service = RecordingService()

    def create_call(
        self,
        customer_id: uuid.UUID,
        call_sid: str,
        from_number: str,
        to_number: str,
        call_direction: CallDirection = CallDirection.INBOUND,
        call_status: CallStatus = CallStatus.CONNECTED,
        telephony: TelephonyProvider = TelephonyProvider.EXOTEL,
        purpose: Optional[str] = None,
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
            purpose=self.utility_service.clean_call_purpose(purpose),
            recording_url=recording_url,
        )

    async def initiate_outbound_call(
        self,
        customer_id: uuid.UUID,
        purpose: Optional[str] = None,
    ) -> Calls:
        customer = self.customer_service.get_by_id(customer_id)
        if not customer:
            raise ResourceNotFoundError(f"Customer with id {customer_id} not found")

        cleaned_purpose = self.utility_service.clean_call_purpose(purpose)

        # Dial Exotel before creating DB records so a failed provider call leaves no orphan rows
        call_sid = await initiate_exotel_call(
            to_number=customer.phone_number,
            custom_field=cleaned_purpose,
        )

        from_number = clean_phone_number(settings.exotel_caller_id or "")
        call = self.create_call(
            customer_id=customer.id,
            call_sid=call_sid,
            from_number=from_number,
            to_number=customer.phone_number,
            call_direction=CallDirection.OUTBOUND,
            call_status=CallStatus.INITIATED,
            telephony=TelephonyProvider.EXOTEL,
            purpose=cleaned_purpose,
        )

        logger.info("Initiated outbound call id=%s call_sid=%s to=%s", call.id, call_sid, customer.phone_number)
        return call

    def update_purpose(self, call_id: uuid.UUID, purpose: str) -> Calls:
        call = self.get_by_id(call_id)
        if not call:
            raise ResourceNotFoundError(f"Call with id {call_id} not found")
        call.purpose = self.utility_service.clean_call_purpose(purpose, required=True)
        return self.update(call)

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

        calls = call_crud.get_all_calls(
            db=self.db,
            skip=skip,
            limit=limit,
            search=search,
            call_status=status,
            call_direction=direction,
            customer_id=customer_id,
            telephony=telephony,
        )
        for call in calls:
            if call.recording_url and call.recording_url.endswith(".wav"):
                call.recording_url = self.recording_service.get_presigned_url_s3(call.recording_url)

        return calls

    def update(self, call: Calls, call_in=None) -> Calls:
        if call_in is None:
            return call_crud.update_call(self.db, call)
        
        if hasattr(call_in, "call_status") and call_in.call_status is not None:
            call.call_status = call_in.call_status
        
        if hasattr(call_in, "end_time") and call_in.end_time is not None:
            call.end_time = call_in.end_time
        
        if hasattr(call_in, "duration") and call_in.duration is not None:
            if call_in.duration < 0:
                raise ValueError("Call duration cannot be negative")
            call.duration = call_in.duration
        
        if hasattr(call_in, "purpose") and call_in.purpose is not None:
            call.purpose = self.utility_service.clean_call_purpose(call_in.purpose, required=True)
        
        if hasattr(call_in, "recording_url") and call_in.recording_url is not None:
            call.recording_url = call_in.recording_url

        return call_crud.update_call(self.db, call)

    def delete(self, call: Calls) -> Calls:
        call_id = call.id
        deleted = call_crud.delete_call(self.db, call)
        self.recording_service.delete(call_id)
        return deleted

    def get_calls_by_customer(self, customer_id: uuid.UUID) -> list[Calls]:
        if not self.customer_service.get_by_id(customer_id):
            raise ResourceNotFoundError(f"Customer with id {customer_id} not found")
        return call_crud.get_calls_by_customer_id(self.db, customer_id)

    # Link caller to a customer record and initialize or resume call tracking
    def handle_call_start(
        self,
        call_data: dict,
        telephony: TelephonyProvider = TelephonyProvider.EXOTEL,
    ) -> tuple[Customer, Calls]:
        from_number = (call_data.get("from") or call_data.get("from_number") or "").strip()
        to_number = (call_data.get("to") or call_data.get("to_number") or "").strip()
        call_sid = (call_data.get("call_id") or call_data.get("call_sid") or "").strip()

        if not call_sid:
            call_sid = f"call_{uuid.uuid4().hex[:16]}"

        # Outbound calls are saved when dialed, so look up call_sid first to keep direction and customer
        existing_call = self.get_by_sid(call_sid)
        if existing_call:
            customer = self.customer_service.get_by_id(existing_call.customer_id)
            if not customer:
                raise ResourceNotFoundError(f"Customer with id {existing_call.customer_id} not found")
            existing_call.call_status = CallStatus.CONNECTED
            existing_call = self.update(existing_call)
            logger.info(
                "Resumed %s call id=%s for call_sid=%s",
                existing_call.call_direction.value,
                existing_call.id,
                call_sid,
            )
            return customer, existing_call

        # Fall back to placeholder values if WebSocket metadata omits caller/callee numbers
        if not from_number:
            from_number = "anonymous"
        if not to_number:
            to_number = "unknown"

        customer_name = (call_data.get("name") or "").strip() or None
        raw_direction = (call_data.get("direction") or "").strip().lower()
        try:
            direction = CallDirection(raw_direction) if raw_direction else CallDirection.INBOUND
        except ValueError:
            direction = CallDirection.INBOUND
        purpose = call_data.get("purpose")

        customer, _ = self.customer_service.get_or_create_by_phone(
            phone_number=from_number,
            name=customer_name,
        )

        call = self.create_call(
            customer_id=customer.id,
            call_sid=call_sid,
            from_number=from_number,
            to_number=to_number,
            call_direction=direction,
            call_status=CallStatus.CONNECTED,
            telephony=telephony,
            purpose=purpose,
        )
        logger.info("Created call record id=%s for call_sid=%s (telephony=%s)", call.id, call_sid, telephony)

        return customer, call

    def handle_call_end(
        self,
        call_sid: str,
        status: Optional[CallStatus] = None,
        duration: Optional[int] = None,
        recording_url: Optional[str] = None,
        transcript: Optional[list[dict]] = None,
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

        if recording_url and recording_url.strip() and not call.recording_url:
            call.recording_url = recording_url.strip()

        if transcript is not None:
            call.transcript = transcript

        return self.update(call)

    async def generate_and_save_summary(self, call_id: uuid.UUID) -> Calls:
        call = self.get_by_id(call_id)
        if not call:
            raise ResourceNotFoundError(f"Call with id {call_id} not found")

        if not self.utility_service.has_user_turns(call.transcript):
            raise ValueError("Call has no conversation transcript to summarize")

        summary = await self.summary_service.generate_summary(call)
        if not summary:
            raise RuntimeError("Failed to generate call summary")

        call.summary = summary
        return self.update(call)