from typing import Optional


class UtilityService:
    def __init__(self):
        pass
    
    def clean_call_purpose(purpose: Optional[str], required: bool = False) -> Optional[str]:
        cleaned = purpose.strip() if purpose else ""
        if not cleaned:
            if required:
                raise ValueError("Call purpose cannot be empty")
            return None
        return cleaned[:255]