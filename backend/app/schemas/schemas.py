from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


# --- Auth ---
class SignupRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=6, max_length=128)
    name: str = Field(..., min_length=2, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: str


class AuthResponse(BaseModel):
    token: str
    user: UserOut


# --- Balls ---
class BallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    match_id: str
    seq: int
    innings: int
    over_number: int
    ball_number: int
    batter: str
    bowler: str
    runs: int
    extras: int
    extra_type: Optional[str] = None
    is_legal: bool
    wicket: bool
    wicket_type: Optional[str] = None
    dismissed_batter: Optional[str] = None
    fielder: Optional[str] = None
    total_runs_ball: int
    commentary: str
    created_at: datetime


class BallsResponse(BaseModel):
    balls: list[BallOut]


# --- Matches ---
class MatchOut(BaseModel):
    id: str
    title: str
    category: str = "men"
    venue: str = "Krikbuzz Demo Stadium"
    scheduled_time: Optional[str] = None
    team_a: str
    team_b: str
    team_a_short: str
    team_b_short: str
    status: str
    current_innings: int
    batting_team: str
    bowling_team: str
    runs: int
    wickets: int
    legal_balls: int
    overs: str
    overs_limit: int
    run_rate: float
    target: Optional[int] = None
    required_run_rate: Optional[float] = None
    first_innings_runs: Optional[int] = None
    first_innings_wickets: Optional[int] = None
    first_innings_balls: Optional[int] = None
    result_summary: Optional[str] = None
    source_type: str
    striker: Optional[str] = None
    non_striker: Optional[str] = None
    current_bowler: Optional[str] = None
    recent_balls: list[str] = Field(default_factory=list)
    last_seq: int
    created_at: datetime
    updated_at: datetime


# --- Predictions ---
class PredictionCreate(BaseModel):
    innings: int = Field(..., ge=1, le=2)
    over: int = Field(..., ge=0, le=50)
    bucket: Literal["0-5", "6-10", "11+"]


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    match_id: str
    innings: int
    over_number: int
    bucket: str
    actual_runs: Optional[int] = None
    points: Optional[int] = None
    result: str
    created_at: datetime


# --- Leaderboard ---
class LeaderboardEntry(BaseModel):
    rank: int
    user_id: str
    username: str
    total_points: int
    total_predictions: int
    correct_predictions: int
    accuracy: float


# --- Chat ---
class ChatCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)


class ChatOut(BaseModel):
    id: str
    user_id: str
    username: str
    role: str
    match_id: str
    text: str
    created_at: datetime


# --- Ask Match ---
class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


class AskResponse(BaseModel):
    answer: str
    source: str = "database-grounded"
