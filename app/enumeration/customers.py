import enum


class ContactPreference(str, enum.Enum):
    CALL = "call"
    EMAIL = "email"
    SMS = "sms"
