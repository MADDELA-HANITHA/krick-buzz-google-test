from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.models import Ball, Match, Prediction

BUCKET_ORDER = {"0-5": 0, "6-10": 1, "11+": 2}


def runs_to_bucket(runs: int) -> str:
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


class PredictionService:
    @staticmethod
    def create_prediction(
        db: Session,
        match_id: str,
        user_id: str,
        innings: int,
        over_number: int,
        bucket: str,
    ) -> Prediction:
        match = db.query(Match).filter(Match.id == match_id).first()
        if not match:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

        # Check if the over has already started (lock rule)
        started = (
            db.query(Ball)
            .filter(
                Ball.match_id == match_id,
                Ball.innings == innings,
                Ball.over_number == over_number,
            )
            .first()
        )
        if started is not None or innings < match.current_innings:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Predictions are locked for this over because it has already started.",
            )

        existing = (
            db.query(Prediction)
            .filter(
                Prediction.user_id == user_id,
                Prediction.match_id == match_id,
                Prediction.innings == innings,
                Prediction.over_number == over_number,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already submitted a prediction for this over.",
            )

        pred = Prediction(
            user_id=user_id,
            match_id=match_id,
            innings=innings,
            over_number=over_number,
            bucket=bucket,
            result="pending",
        )
        db.add(pred)
        db.commit()
        db.refresh(pred)
        return pred

    @staticmethod
    def score_completed_over(db: Session, match_id: str, innings: int, over_number: int) -> int:
        over_balls = (
            db.query(Ball)
            .filter(
                Ball.match_id == match_id,
                Ball.innings == innings,
                Ball.over_number == over_number,
            )
            .all()
        )
        if not over_balls:
            return 0
        actual_runs = sum(b.total_runs_ball for b in over_balls)
        actual_bucket = runs_to_bucket(actual_runs)
        actual_idx = BUCKET_ORDER[actual_bucket]

        preds = (
            db.query(Prediction)
            .filter(
                Prediction.match_id == match_id,
                Prediction.innings == innings,
                Prediction.over_number == over_number,
                Prediction.result == "pending",
            )
            .all()
        )
        count = 0
        for p in preds:
            p.actual_runs = actual_runs
            p_idx = BUCKET_ORDER.get(p.bucket, -10)
            if p_idx == actual_idx:
                p.points = 10
                p.result = "exact"
            elif abs(p_idx - actual_idx) == 1:
                p.points = 3
                p.result = "adjacent"
            else:
                p.points = 0
                p.result = "missed"
            count += 1
        if count > 0:
            db.commit()
        return count
