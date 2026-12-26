import re
from typing import Tuple

from app.core.config import get_settings

settings = get_settings()

# Deterministic abusive/prohibited content list for fallback moderation
BLOCKED_PATTERNS = [
    r"\bf+u+c+k+\w*\b",
    r"\bs+h+i+t+\w*\b",
    r"\bb+i+t+c+h+\w*\b",
    r"\ba+s+s+h+o+l+e+\w*\b",
    r"\bb+a+s+t+a+r+d+\w*\b",
    r"\bidiot\b",
    r"\bmoron\b",
    r"\bkill yourself\b",
    r"\bmatch fixing scam\b",
    r"\bfree bitcoin\b",
    r"\bclick this link\b",
]


class ModerationService:
    """Moderates fan chat messages. Returns (allowed, reason)."""

    @staticmethod
    def moderate(text: str) -> Tuple[bool, str]:
        cleaned = (text or "").strip()
        if not cleaned:
            return False, "Message cannot be empty."
        if len(cleaned) > 500:
            return False, "Message exceeds 500 characters."
        lowered = cleaned.lower()
        for pattern in BLOCKED_PATTERNS:
            if re.search(pattern, lowered, flags=re.IGNORECASE):
                return False, "Message rejected by moderation: abusive or prohibited content detected."
        return True, "ok"
