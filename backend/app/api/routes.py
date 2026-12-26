from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.ai.assistant import MatchAssistantService
from app.core.deps import get_current_user, require_admin
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import SessionLocal, get_db
from app.models.models import Ball, ChatMessage, Match, Prediction, User
from app.schemas.schemas import (
    AskRequest,
    AskResponse,
    AuthResponse,
    BallOut,
    BallsResponse,
    ChatCreate,
    LeaderboardEntry,
    LoginRequest,
    MatchOut,
    PredictionCreate,
    PredictionOut,
    SignupRequest,
    UserOut,
)
from app.services.chat_service import ChatService
from app.services.leaderboard_service import LeaderboardService
from app.services.prediction_service import PredictionService
from app.services.scorecard_service import ScorecardService
from app.simulator.engine import simulator
from app.websocket.manager import ws_manager

router = APIRouter()


# --- Health ---
@router.get("/api/health")
def health_check():
    return {"status": "ok"}


# --- Auth ---
@router.post("/api/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered. Please use the Login page instead.",
        )
    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role="fan",  # Never allow public admin signup
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.id, role=user.role)
    return AuthResponse(token=token, user=UserOut.model_validate(user))


@router.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    token = create_access_token(subject=user.id, role=user.role)
    return AuthResponse(token=token, user=UserOut.model_validate(user))


@router.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/api/auth/forgot-password")
def forgot_password(payload: dict, db: Session = Depends(get_db)):
    import os
    import smtplib
    from email.message import EmailMessage
    from app.core.config import get_settings

    settings = get_settings()
    email = str(payload.get("email", "")).strip().lower()
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is required.")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"message": "If an account exists for this email, a password reset link has been sent."}

    reset_token = create_access_token(subject=user.id, role=user.role, extra_claims={"purpose": "password_reset"})
    reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={reset_token}"

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USERNAME", "")
    smtp_pass = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM_EMAIL", smtp_user or "noreply@krikbuzz.local")

    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Reset your Krikbuzz Live password"
            msg["From"] = smtp_from
            msg["To"] = email
            msg.set_content(f"Click the link below to reset your password:\n\n{reset_link}\n\nThis link expires in 24 hours.")
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            return {"message": "Password reset link has been sent to your email."}
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to send email: {exc}")

    return {
        "message": "SMTP is not configured on this server (local development mode). Use the reset link below:",
        "dev_reset_link": reset_link,
    }


@router.post("/api/auth/reset-password")
def reset_password(payload: dict, db: Session = Depends(get_db)):
    from app.core.security import decode_access_token

    token = str(payload.get("token", "")).strip()
    new_password = str(payload.get("new_password", ""))
    if not token or len(new_password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid token and password (min 6 chars) are required.")

    decoded = decode_access_token(token)
    if not decoded or decoded.get("purpose") != "password_reset" or "sub" not in decoded:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired password reset link.")

    user = db.query(User).filter(User.id == decoded["sub"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.password_hash = hash_password(new_password)
    db.commit()
    return {"message": "Password updated successfully. You can now log in with your new password."}


# --- Matches ---
@router.get("/api/matches", response_model=list[MatchOut])
def list_matches(db: Session = Depends(get_db)):
    simulator.ensure_demo_match(db, "demo")
    matches = db.query(Match).order_by(Match.created_at.desc()).all()
    return [ScorecardService.match_to_out(db, m) for m in matches]


@router.get("/api/matches/{match_id}", response_model=MatchOut)
def get_match(match_id: str, db: Session = Depends(get_db)):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match and match_id == "demo":
        match = simulator.ensure_demo_match(db, "demo")
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    return ScorecardService.match_to_out(db, match)


@router.get("/api/matches/{match_id}/balls", response_model=BallsResponse)
def get_match_balls(
    match_id: str,
    since: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    balls = (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .all()
    )
    return BallsResponse(balls=[BallOut.model_validate(b) for b in balls])


@router.get("/api/matches/{match_id}/scorecard")
def get_scorecard(
    match_id: str,
    innings: int | None = Query(None, ge=1, le=2),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    return ScorecardService.build_scorecard(db, match, innings=innings)


# --- Predictions ---
@router.post("/api/matches/{match_id}/predictions", response_model=PredictionOut, status_code=status.HTTP_201_CREATED)
def submit_prediction(
    match_id: str,
    payload: PredictionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pred = PredictionService.create_prediction(
        db=db,
        match_id=match_id,
        user_id=current_user.id,
        innings=payload.innings,
        over_number=payload.over,
        bucket=payload.bucket,
    )
    return PredictionOut.model_validate(pred)


@router.get("/api/matches/{match_id}/predictions/me", response_model=list[PredictionOut])
def my_predictions(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    preds = (
        db.query(Prediction)
        .filter(Prediction.match_id == match_id, Prediction.user_id == current_user.id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    return [PredictionOut.model_validate(p) for p in preds]


# --- Leaderboard ---
@router.get("/api/matches/{match_id}/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(match_id: str, db: Session = Depends(get_db)):
    return LeaderboardService.get_leaderboard(db, match_id)


# --- Fan Chat ---
@router.get("/api/matches/{match_id}/chat")
def list_chat(match_id: str, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    return {"messages": ChatService.list_messages(db, match_id, limit=limit)}


@router.post("/api/matches/{match_id}/chat", status_code=status.HTTP_201_CREATED)
async def post_chat(
    match_id: str,
    payload: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = ChatService.post_message(db, match_id, current_user, payload.text)
    await ws_manager.broadcast(match_id, {"type": "chat", **msg})
    return msg


# --- Ask the Match ---
@router.post("/api/matches/{match_id}/ask", response_model=AskResponse)
def ask_match(
    match_id: str,
    payload: AskRequest,
    db: Session = Depends(get_db),
):
    answer = MatchAssistantService.answer_question(db, match_id, payload.question)
    return AskResponse(answer=answer, source="database-grounded")


# --- Simulator & Admin ---
@router.post("/api/matches/{match_id}/simulate")
async def trigger_simulate(
    match_id: str,
    _admin: User = Depends(require_admin),
):
    ball = await simulator.generate_next_ball(match_id)
    return {"status": "ok", "ball": ball}


@router.get("/api/admin/overview")
def admin_overview(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "users_count": db.query(User).count(),
        "matches_count": db.query(Match).count(),
        "balls_count": db.query(Ball).count(),
        "predictions_count": db.query(Prediction).count(),
        "chat_count": db.query(ChatMessage).count(),
        "connected_fans": ws_manager.total_connections(),
        "simulator_status": simulator.status_label,
        "server_health": "healthy",
    }


@router.post("/api/admin/simulator/{action}")
async def control_simulator(
    action: str,
    match_id: str = Query("demo"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if action == "start":
        simulator.start()
    elif action == "pause":
        simulator.pause()
    elif action == "resume":
        simulator.resume()
    elif action == "reset":
        simulator.reset_match(db, match_id)
        await ws_manager.broadcast(match_id, {"type": "reset", "matchId": match_id})
    elif action == "ball":
        ball = await simulator.generate_next_ball(match_id)
        return {"status": simulator.status_label, "ball": ball}
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid simulator action.")
    return {"status": simulator.status_label}


@router.get("/api/admin/users", response_model=list[UserOut])
def admin_list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).limit(200).all()
    return [UserOut.model_validate(u) for u in users]


# --- WebSocket ---
@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    matchId: str = Query("demo"),
    since: int = Query(0, ge=0),
):
    await ws_manager.connect(matchId, websocket)
    try:
        # Replay missed deliveries in ascending sequence order
        db = SessionLocal()
        try:
            missed = (
                db.query(Ball)
                .filter(Ball.match_id == matchId, Ball.seq > since)
                .order_by(Ball.seq.asc())
                .all()
            )
            for b in missed:
                await ws_manager.send_personal(
                    websocket,
                    {
                        "type": "ball",
                        "seq": b.seq,
                        "matchId": b.match_id,
                        "innings": b.innings,
                        "over": b.over_number,
                        "ball": b.ball_number,
                        "batter": b.batter,
                        "bowler": b.bowler,
                        "runs": b.runs,
                        "extras": b.extras,
                        "extra_type": b.extra_type,
                        "is_legal": b.is_legal,
                        "wicket": b.wicket,
                        "wicket_type": b.wicket_type,
                        "total_runs_ball": b.total_runs_ball,
                        "commentary": b.commentary,
                        "created_at": b.created_at.isoformat(),
                        "replay": True,
                    },
                )
        finally:
            db.close()

        # Keep alive and respond to ping/pong heartbeats
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        await ws_manager.disconnect(matchId, websocket)
    except Exception:
        await ws_manager.disconnect(matchId, websocket)
