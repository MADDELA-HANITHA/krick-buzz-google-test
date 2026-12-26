from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="fan")  # "fan" or "admin"
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions = relationship("Prediction", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class Match(Base):
    __tablename__ = "matches"

    id = Column(String(64), primary_key=True)
    title = Column(String(200), nullable=False, default="Demo Simulation T20")
    category = Column(String(16), nullable=False, default="men")  # "men" or "women"
    venue = Column(String(150), nullable=False, default="Krikbuzz Demo Stadium")
    scheduled_time = Column(String(64), nullable=True)
    team_a = Column(String(100), nullable=False)
    team_b = Column(String(100), nullable=False)
    team_a_short = Column(String(10), nullable=False, default="TMA")
    team_b_short = Column(String(10), nullable=False, default="TMB")
    status = Column(String(32), nullable=False, default="live")  # live, paused, completed
    current_innings = Column(Integer, nullable=False, default=1)
    batting_team = Column(String(100), nullable=False)
    bowling_team = Column(String(100), nullable=False)
    runs = Column(Integer, nullable=False, default=0)
    wickets = Column(Integer, nullable=False, default=0)
    legal_balls = Column(Integer, nullable=False, default=0)
    overs_limit = Column(Integer, nullable=False, default=20)
    target = Column(Integer, nullable=True)
    first_innings_runs = Column(Integer, nullable=True)
    first_innings_wickets = Column(Integer, nullable=True)
    first_innings_balls = Column(Integer, nullable=True)
    result_summary = Column(String(255), nullable=True)
    source_type = Column(String(40), nullable=False, default="DEMO SIMULATION")
    striker = Column(String(100), nullable=True)
    non_striker = Column(String(100), nullable=True)
    current_bowler = Column(String(100), nullable=True)
    next_batter_index = Column(Integer, nullable=False, default=2)
    bowler_index = Column(Integer, nullable=False, default=0)
    last_seq = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    balls = relationship("Ball", back_populates="match", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="match", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="match", cascade="all, delete-orphan")


class Ball(Base):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        Index("ix_balls_match_innings_over", "match_id", "innings", "over_number"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    seq = Column(Integer, nullable=False)
    innings = Column(Integer, nullable=False, default=1)
    over_number = Column(Integer, nullable=False, default=0)  # 0-indexed over
    ball_number = Column(Integer, nullable=False, default=1)  # 1..6 legal ball (or current ball index for extra)
    batter = Column(String(100), nullable=False)
    bowler = Column(String(100), nullable=False)
    runs = Column(Integer, nullable=False, default=0)  # batter runs
    extras = Column(Integer, nullable=False, default=0)
    extra_type = Column(String(20), nullable=True)  # wide, noball, bye, legbye, None
    is_legal = Column(Boolean, nullable=False, default=True)
    wicket = Column(Boolean, nullable=False, default=False)
    wicket_type = Column(String(50), nullable=True)
    dismissed_batter = Column(String(100), nullable=True)
    fielder = Column(String(100), nullable=True)
    total_runs_ball = Column(Integer, nullable=False, default=0)
    commentary = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    match = relationship("Match", back_populates="balls")


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("user_id", "match_id", "innings", "over_number", name="uq_prediction_user_over"),
        Index("ix_predictions_match_over", "match_id", "innings", "over_number"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    innings = Column(Integer, nullable=False, default=1)
    over_number = Column(Integer, nullable=False)
    bucket = Column(String(16), nullable=False)  # "0-5", "6-10", "11+"
    actual_runs = Column(Integer, nullable=True)
    points = Column(Integer, nullable=True)
    result = Column(String(24), nullable=False, default="pending")  # pending, exact, adjacent, missed
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="predictions")
    match = relationship("Match", back_populates="predictions")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_match_created", "match_id", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="messages")
    match = relationship("Match", back_populates="messages")
