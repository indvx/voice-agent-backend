import logging
from typing import Optional

from app.enumeration.calls import CallStatus, TelephonyProvider

logger = logging.getLogger(__name__)

PROVIDER_STATUS_MAP: dict[TelephonyProvider, dict[str, CallStatus]] = {
    TelephonyProvider.EXOTEL: {
        "completed": CallStatus.COMPLETED,
        "failed": CallStatus.FAILED,
        "canceled": CallStatus.FAILED,
        "cancelled": CallStatus.FAILED,
        "busy": CallStatus.BUSY,
        "no-answer": CallStatus.NOT_ANSWERED,
        "not-answered": CallStatus.NOT_ANSWERED,
        "connected": CallStatus.CONNECTED,
        "in-progress": CallStatus.CONNECTED,
        "ringing": CallStatus.RINGING,
        "initiated": CallStatus.INITIATED,
        "queued": CallStatus.INITIATED,
        "stream_stopped": CallStatus.COMPLETED,
    },
    TelephonyProvider.TELNYX: {
        "call.completed": CallStatus.COMPLETED,
        "completed": CallStatus.COMPLETED,
        "failed": CallStatus.FAILED,
        "busy": CallStatus.BUSY,
        "no_answer": CallStatus.NOT_ANSWERED,
        "not_answered": CallStatus.NOT_ANSWERED,
        "answered": CallStatus.CONNECTED,
        "ringing": CallStatus.RINGING,
        "initiated": CallStatus.INITIATED,
    },
    TelephonyProvider.TWILIO: {
        "completed": CallStatus.COMPLETED,
        "failed": CallStatus.FAILED,
        "busy": CallStatus.BUSY,
        "no-answer": CallStatus.NOT_ANSWERED,
        "in-progress": CallStatus.CONNECTED,
        "ringing": CallStatus.RINGING,
        "queued": CallStatus.INITIATED,
    },
    TelephonyProvider.PLIVO: {
        "completed": CallStatus.COMPLETED,
        "failed": CallStatus.FAILED,
        "busy": CallStatus.BUSY,
        "no-answer": CallStatus.NOT_ANSWERED,
        "in-progress": CallStatus.CONNECTED,
        "ringing": CallStatus.RINGING,
        "initiated": CallStatus.INITIATED,
    },
}


def normalize_call_status(
    provider: TelephonyProvider,
    raw_status: Optional[str | CallStatus],
) -> Optional[CallStatus]:
    if raw_status is None:
        return None
    if isinstance(raw_status, CallStatus):
        return raw_status

    cleaned = raw_status.strip().lower()
    if not cleaned:
        return None

    mapped = PROVIDER_STATUS_MAP.get(provider, {}).get(cleaned)
    if mapped is not None:
        return mapped

    try:
        return CallStatus(cleaned)
    except ValueError:
        # Fall back to completed so unexpected provider states don't block call cleanup
        logger.warning(
            "Unknown status '%s' from provider '%s'; defaulting to COMPLETED",
            raw_status,
            provider.value,
        )
        return CallStatus.COMPLETED


def parse_call_duration(raw_duration: Optional[int | str]) -> Optional[int]:
    if raw_duration is None:
        return None
    try:
        # Parse through float first since some providers send decimals like "12.0"
        return max(0, int(float(str(raw_duration))))
    except (ValueError, TypeError):
        logger.warning("Could not parse call duration value: %r", raw_duration)
        return None
