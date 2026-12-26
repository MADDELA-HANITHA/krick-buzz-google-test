from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.models import Prediction, User
from app.schemas.schemas import LeaderboardEntry


class LeaderboardService:
    @staticmethod
    def get_leaderboard(db: Session, match_id: str) -> list[LeaderboardEntry]:
        rows = (
            db.query(Prediction, User)
            .join(User, User.id == Prediction.user_id)
            .filter(Prediction.match_id == match_id)
            .all()
        )
        stats: dict[str, dict] = defaultdict(
            lambda: {"username": "", "total_points": 0, "total_predictions": 0, "correct_predictions": 0}
        )
        for pred, user in rows:
            s = stats[user.id]
            s["username"] = user.name
            if pred.result != "pending":
                s["total_predictions"] += 1
                s["total_points"] += pred.points or 0
                if pred.result == "exact":
                    s["correct_predictions"] += 1

        ranked = sorted(
            stats.items(),
            key=lambda kv: (-kv[1]["total_points"], -kv[1]["correct_predictions"], kv[1]["username"].lower()),
        )

        entries: list[LeaderboardEntry] = []
        for idx, (user_id, s) in enumerate(ranked, start=1):
            acc = (
                round((s["correct_predictions"] / s["total_predictions"]) * 100.0, 1)
                if s["total_predictions"] > 0
                else 0.0
            )
            entries.append(
                LeaderboardEntry(
                    rank=idx,
                    user_id=user_id,
                    username=s["username"],
                    total_points=s["total_points"],
                    total_predictions=s["total_predictions"],
                    correct_predictions=s["correct_predictions"],
                    accuracy=acc,
                )
            )
        return entries
