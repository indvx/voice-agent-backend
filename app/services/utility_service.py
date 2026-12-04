from typing import Optional


class UtilityService:
    def __init__(self):
        pass
    
    def clean_call_purpose(self, purpose: Optional[str], required: bool = False) -> Optional[str]:
        cleaned = purpose.strip() if purpose else ""
        if not cleaned:
            if required:
                raise ValueError("Call purpose cannot be empty")
            return None
        return cleaned[:255]

    def has_user_turns(self, entries: Optional[list[dict]]) -> bool:
        if not entries:
            return False
        return any(
            entry.get("role") == "user" and bool((entry.get("content") or "").strip())
            for entry in entries
        )

    def format_transcript(self, entries: Optional[list[dict]]) -> str:
        if not entries:
            return ""
        lines = []
        for entry in entries:
            content = (entry.get("content") or "").strip()
            if not content:
                continue
            speaker = "Caller" if entry.get("role") == "user" else "Agent"
            lines.append(f"{speaker}: {content}")
        return "\n".join(lines)