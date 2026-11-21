import enum


class CallDirection(str, enum.Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallStatus(str, enum.Enum):
    INITIATED = "initiated"
    RINGING = "ringing"
    CONNECTED = "connected"
    COMPLETED = "completed"
    FAILED = "failed"
    BUSY = "busy"
    NOT_ANSWERED = "not-answered"


class Telephony(str, enum.Enum):
    EXOTEL = "exotel"
    TWILIO = "twilio"
    PLIVO = "plivo"
    TELNYX = "telnyx"


TelephonyProvider = Telephony
