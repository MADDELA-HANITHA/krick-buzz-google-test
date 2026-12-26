import time
from collections import defaultdict, deque

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.moderation import ModerationService
from app.models.models import ChatMessage, User

# In-memory sliding window rate limiter: 5 messages per 10 seconds per user
_USER_TIMESTAMPS: dict[str, deque[float]] = defaultdict(deque)
RATE_LIMIT_MAX = 5
RATE_LIMIT_WINDOW = 10.0


class ChatService:
    @staticmethod
    def reset_rate_limits() -> None:
        _USER_TIMESTAMPS.clear()

    @staticmethod
    def post_message(db: Session, match_id: str, user: User, text: str) -> dict:
        now = time.monotonic()
        dq = _USER_TIMESTAMPS[user.id]
        while dq and now - dq[0] > RATE_LIMIT_WINDOW:
            dq.popleft()
        if len(dq) >= RATE_LIMIT_MAX:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: max {RATE_LIMIT_MAX} messages per {int(RATE_LIMIT_WINDOW)} seconds.",
            )

        allowed, reason = ModerationService.moderate(text)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=reason,
            )

        dq.append(now)
        msg = ChatMessage(user_id=user.id, match_id=match_id, text=text.strip())
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return {
            "id": msg.id,
            "user_id": user.id,
            "username": user.name,
            "role": user.role,
            "match_id": msg.match_id,
            "text": msg.text,
            "created_at": msg.created_at.isoformat(),
        }

    @staticmethod
    def list_messages(db: Session, match_id: str, limit: int = 50) -> list[dict]:
        rows = (
            db.query(ChatMessage, User)
            .join(User, User.id == ChatMessage.user_id)
            .filter(ChatMessage.match_id == match_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": msg.id,
                "user_id": user.id,
                "username": user.name,
                "role": user.role,
                "match_id": msg.match_id,
                "text": msg.text,
                "created_at": msg.created_at.isoformat(),
            }
            for msg, user in reversed(rows)
        ]
