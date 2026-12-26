import asyncio
import random
from typing import Optional

from sqlalchemy.orm import Session

from app.ai.commentary import AICommentaryService
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.models import Ball, Match, Prediction
from app.services.prediction_service import PredictionService
from app.websocket.manager import ws_manager

settings = get_settings()

# Real Indian and International player rosters for Men's and Women's Demo Simulations
DEMO_TEAMS = {
    "India": {
        "short": "IND",
        "batters": [
            "Rohit Sharma", "Shubman Gill", "Virat Kohli", "Abhishek Sharma",
            "Suryakumar Yadav", "KL Rahul", "Rishabh Pant", "Hardik Pandya",
            "Ravindra Jadeja", "Jasprit Bumrah", "Mohammed Siraj",
        ],
        "bowlers": ["Jasprit Bumrah", "Mohammed Siraj", "Hardik Pandya", "Ravindra Jadeja", "Kuldeep Yadav"],
    },
    "Australia": {
        "short": "AUS",
        "batters": [
            "Travis Head", "Mitchell Marsh", "Steve Smith", "Marnus Labuschagne",
            "Glenn Maxwell", "Alex Carey", "Marcus Stoinis", "Pat Cummins",
            "Mitchell Starc", "Adam Zampa", "Josh Hazlewood",
        ],
        "bowlers": ["Pat Cummins", "Mitchell Starc", "Josh Hazlewood", "Adam Zampa", "Glenn Maxwell"],
    },
    "India Women": {
        "short": "IND-W",
        "batters": [
            "Smriti Mandhana", "Shafali Verma", "Jemimah Rodrigues", "Harmanpreet Kaur",
            "Richa Ghosh", "Deepti Sharma", "Pooja Vastrakar", "Radha Yadav",
            "Sneh Rana", "Renuka Singh", "Shreyanka Patil",
        ],
        "bowlers": ["Renuka Singh", "Pooja Vastrakar", "Deepti Sharma", "Radha Yadav", "Shreyanka Patil"],
    },
    "Australia Women": {
        "short": "AUS-W",
        "batters": [
            "Alyssa Healy", "Beth Mooney", "Ellyse Perry", "Meg Lanning",
            "Ashleigh Gardner", "Tahlia McGrath", "Annabel Sutherland", "Georgia Wareham",
            "Megan Schutt", "Alana King", "Sophie Molineux",
        ],
        "bowlers": ["Megan Schutt", "Ellyse Perry", "Ashleigh Gardner", "Alana King", "Sophie Molineux"],
    },
}

WICKET_TYPES = ["caught", "bowled", "lbw", "caught behind", "stumped", "run out"]


def _get_team_roster(team_name: str | None, category: str = "men", fallback_role: str = "bat") -> dict:
    """Safely look up a genuine team roster without ever raising KeyError."""
    if team_name and team_name in DEMO_TEAMS:
        return DEMO_TEAMS[team_name]
    if category == "women":
        return DEMO_TEAMS["India Women"] if fallback_role == "bat" else DEMO_TEAMS["Australia Women"]
    return DEMO_TEAMS["India"] if fallback_role == "bat" else DEMO_TEAMS["Australia"]


class CricketSimulatorService:
    def __init__(self) -> None:
        self._task: Optional[asyncio.Task] = None
        self._running: bool = False
        self._paused: bool = False
        self._lock = asyncio.Lock()

    @property
    def is_running(self) -> bool:
        return self._running and not self._paused

    @property
    def status_label(self) -> str:
        if not self._running:
            return "stopped"
        if self._paused:
            return "paused"
        return "running"

    def ensure_demo_match(self, db: Session, match_id: str = "demo") -> Match:
        match = db.query(Match).filter(Match.id == match_id).first()
        if match:
            return match
        team_a = "India"
        team_b = "Australia"
        match = Match(
            id=match_id,
            title="India vs Australia — T20I (Demo Simulation)",
            category="men",
            venue="Wankhede Stadium, Mumbai",
            scheduled_time="LIVE NOW",
            team_a=team_a,
            team_b=team_b,
            team_a_short=DEMO_TEAMS[team_a]["short"],
            team_b_short=DEMO_TEAMS[team_b]["short"],
            status="live",
            current_innings=1,
            batting_team=team_a,
            bowling_team=team_b,
            runs=0,
            wickets=0,
            legal_balls=0,
            overs_limit=settings.DEFAULT_OVERS_PER_INNINGS,
            target=None,
            source_type="DEMO SIMULATION",
            striker=DEMO_TEAMS[team_a]["batters"][0],
            non_striker=DEMO_TEAMS[team_a]["batters"][1],
            current_bowler=DEMO_TEAMS[team_b]["bowlers"][0],
            next_batter_index=2,
            bowler_index=0,
            last_seq=0,
        )
        db.add(match)
        db.commit()
        db.refresh(match)
        return match

    def reset_match(self, db: Session, match_id: str = "demo") -> Match:
        db.query(Ball).filter(Ball.match_id == match_id).delete()
        db.query(Prediction).filter(Prediction.match_id == match_id).delete()
        match = db.query(Match).filter(Match.id == match_id).first()
        is_women = (match_id == "demo-women") or (match is not None and match.category == "women")
        team_a = "India Women" if is_women else "India"
        team_b = "Australia Women" if is_women else "Australia"
        if not match:
            return self.ensure_demo_match(db, match_id)
        match.category = "women" if is_women else "men"
        match.team_a = team_a
        match.team_b = team_b
        match.team_a_short = DEMO_TEAMS[team_a]["short"]
        match.team_b_short = DEMO_TEAMS[team_b]["short"]
        match.status = "live"
        match.current_innings = 1
        match.batting_team = team_a
        match.bowling_team = team_b
        match.runs = 0
        match.wickets = 0
        match.legal_balls = 0
        match.target = None
        match.first_innings_runs = None
        match.first_innings_wickets = None
        match.first_innings_balls = None
        match.result_summary = None
        match.striker = DEMO_TEAMS[team_a]["batters"][0]
        match.non_striker = DEMO_TEAMS[team_a]["batters"][1]
        match.current_bowler = DEMO_TEAMS[team_b]["bowlers"][0]
        match.next_batter_index = 2
        match.bowler_index = 0
        match.last_seq = 0
        db.commit()
        db.refresh(match)
        return match

    def _roll_delivery(self) -> dict:
        r = random.random()
        if r < 0.045:
            return {"runs": 0, "extras": 0, "extra_type": None, "is_legal": True, "wicket": True, "wicket_type": random.choice(WICKET_TYPES)}
        if r < 0.085:
            return {"runs": 0, "extras": 1, "extra_type": "wide", "is_legal": False, "wicket": False, "wicket_type": None}
        if r < 0.105:
            nb_runs = random.choice([0, 1, 4])
            return {"runs": nb_runs, "extras": 1, "extra_type": "noball", "is_legal": False, "wicket": False, "wicket_type": None}
        if r < 0.12:
            return {"runs": 0, "extras": random.choice([1, 2]), "extra_type": "legbye", "is_legal": True, "wicket": False, "wicket_type": None}
        if r < 0.13:
            return {"runs": 0, "extras": 1, "extra_type": "bye", "is_legal": True, "wicket": False, "wicket_type": None}
        # Standard legal deliveries
        outcome = random.choices([0, 1, 2, 3, 4, 6], weights=[30, 34, 13, 2, 13, 8], k=1)[0]
        return {"runs": outcome, "extras": 0, "extra_type": None, "is_legal": True, "wicket": False, "wicket_type": None}

    async def generate_next_ball(self, match_id: str = "demo", forced_outcome: Optional[dict] = None) -> Optional[dict]:
        async with self._lock:
            db = SessionLocal()
            try:
                match = self.ensure_demo_match(db, match_id)
                if match.status == "completed":
                    # Auto-restart demo match after completion so it remains always-live
                    match = self.reset_match(db, match_id)

                bat_roster = _get_team_roster(match.batting_team, match.category, "bat")["batters"]
                bowl_roster = _get_team_roster(match.bowling_team, match.category, "bowl")["bowlers"]

                striker = match.striker or bat_roster[0]
                non_striker = match.non_striker or bat_roster[1]
                bowler = match.current_bowler or bowl_roster[0]

                outcome = forced_outcome if forced_outcome is not None else self._roll_delivery()
                runs = int(outcome["runs"])
                extras = int(outcome["extras"])
                extra_type = outcome["extra_type"]
                is_legal = bool(outcome["is_legal"])
                wicket = bool(outcome["wicket"])
                wicket_type = outcome["wicket_type"]
                total_runs_ball = runs + extras

                over_number = match.legal_balls // 6
                ball_in_over_before = match.legal_balls % 6
                ball_number = ball_in_over_before + 1 if is_legal else max(ball_in_over_before, 1)

                seq = match.last_seq + 1
                fielder = None
                if wicket and wicket_type in ("caught", "caught behind", "stumped", "run out"):
                    field_candidates = [
                        p
                        for p in _get_team_roster(match.bowling_team, match.category, "bowl")["batters"]
                        if p != bowler
                    ]
                    fielder = random.choice(field_candidates) if field_candidates else "Fielder"

                commentary = AICommentaryService.deterministic_commentary(
                    striker, bowler, runs, extras, extra_type, wicket, wicket_type
                )

                ball = Ball(
                    match_id=match.id,
                    seq=seq,
                    innings=match.current_innings,
                    over_number=over_number,
                    ball_number=ball_number,
                    batter=striker,
                    bowler=bowler,
                    runs=runs,
                    extras=extras,
                    extra_type=extra_type,
                    is_legal=is_legal,
                    wicket=wicket,
                    wicket_type=wicket_type,
                    dismissed_batter=striker if wicket else None,
                    fielder=fielder,
                    total_runs_ball=total_runs_ball,
                    commentary=commentary,
                )
                db.add(ball)

                # Update match totals
                match.runs += total_runs_ball
                match.last_seq = seq
                if is_legal:
                    match.legal_balls += 1

                if wicket:
                    match.wickets += 1
                    if match.next_batter_index < len(bat_roster):
                        match.striker = bat_roster[match.next_batter_index]
                        match.next_batter_index += 1
                    else:
                        match.striker = None
                else:
                    match.striker = striker
                    match.non_striker = non_striker
                    # Rotate strike on odd batter runs (or odd bye/legbye)
                    if extra_type in (None, "noball", "bye", "legbye"):
                        rot_runs = runs if extra_type in (None, "noball") else extras
                        if rot_runs % 2 == 1:
                            match.striker, match.non_striker = match.non_striker, match.striker

                over_completed = is_legal and (match.legal_balls % 6 == 0)
                if over_completed:
                    # End of over strike swap & bowler change
                    match.striker, match.non_striker = match.non_striker, match.striker
                    match.bowler_index = (match.bowler_index + 1) % len(bowl_roster)
                    match.current_bowler = bowl_roster[match.bowler_index]

                db.commit()

                # Score predictions after over finishes
                if over_completed:
                    PredictionService.score_completed_over(db, match.id, match.current_innings, over_number)

                # Check innings / match completion
                max_balls = match.overs_limit * 6
                innings_done = match.wickets >= 10 or match.legal_balls >= max_balls
                if match.current_innings == 1 and innings_done:
                    match.first_innings_runs = match.runs
                    match.first_innings_wickets = match.wickets
                    match.first_innings_balls = match.legal_balls
                    match.target = match.runs + 1
                    match.current_innings = 2
                    match.batting_team, match.bowling_team = match.bowling_team, match.batting_team
                    match.runs = 0
                    match.wickets = 0
                    match.legal_balls = 0
                    new_bat = _get_team_roster(match.batting_team, match.category, "bat")["batters"]
                    new_bowl = _get_team_roster(match.bowling_team, match.category, "bowl")["bowlers"]
                    match.striker = new_bat[0]
                    match.non_striker = new_bat[1]
                    match.current_bowler = new_bowl[0]
                    match.next_batter_index = 2
                    match.bowler_index = 0
                    db.commit()
                elif match.current_innings == 2:
                    if match.target is not None and match.runs >= match.target:
                        match.status = "completed"
                        match.result_summary = f"{match.batting_team} won by {10 - match.wickets} wicket(s)"
                        db.commit()
                    elif innings_done:
                        match.status = "completed"
                        if match.target is not None and match.runs == match.target - 1:
                            match.result_summary = "Match Tied"
                        else:
                            margin = (match.target - 1 - match.runs) if match.target else 0
                            match.result_summary = f"{match.bowling_team} won by {margin} run(s)"
                        db.commit()

                payload = {
                    "type": "ball",
                    "seq": ball.seq,
                    "matchId": match.id,
                    "innings": ball.innings,
                    "over": ball.over_number,
                    "ball": ball.ball_number,
                    "batter": ball.batter,
                    "bowler": ball.bowler,
                    "runs": ball.runs,
                    "extras": ball.extras,
                    "extra_type": ball.extra_type,
                    "is_legal": ball.is_legal,
                    "wicket": ball.wicket,
                    "wicket_type": ball.wicket_type,
                    "total_runs_ball": ball.total_runs_ball,
                    "commentary": ball.commentary,
                    "created_at": ball.created_at.isoformat(),
                    "score": {
                        "runs": match.runs,
                        "wickets": match.wickets,
                        "legal_balls": match.legal_balls,
                        "overs": f"{match.legal_balls // 6}.{match.legal_balls % 6}",
                        "innings": match.current_innings,
                        "batting_team": match.batting_team,
                        "bowling_team": match.bowling_team,
                        "target": match.target,
                        "status": match.status,
                        "striker": match.striker,
                        "non_striker": match.non_striker,
                        "current_bowler": match.current_bowler,
                        "result_summary": match.result_summary,
                    },
                }

                await ws_manager.broadcast(match.id, payload)
                return payload
            finally:
                db.close()

    def seed_additional_matches(self, db: Session) -> None:
        presets = [
            dict(
                id="demo-women",
                title="India Women vs Australia Women — T20I (Demo Simulation)",
                category="women",
                venue="M. Chinnaswamy Stadium, Bengaluru",
                scheduled_time="LIVE NOW",
                team_a="India Women",
                team_b="Australia Women",
                team_a_short="IND-W",
                team_b_short="AUS-W",
                status="live",
                current_innings=1,
                batting_team="India Women",
                bowling_team="Australia Women",
                runs=0,
                wickets=0,
                legal_balls=0,
                overs_limit=20,
                striker=DEMO_TEAMS["India Women"]["batters"][0],
                non_striker=DEMO_TEAMS["India Women"]["batters"][1],
                current_bowler=DEMO_TEAMS["Australia Women"]["bowlers"][0],
            ),
            dict(
                id="upcoming-men-odi",
                title="India vs Australia — 1st ODI (50 Overs)",
                category="men",
                venue="Narendra Modi Stadium, Ahmedabad",
                scheduled_time="Tomorrow, 2:00 PM",
                team_a="India",
                team_b="Australia",
                team_a_short="IND",
                team_b_short="AUS",
                status="upcoming",
                current_innings=1,
                batting_team="India",
                bowling_team="Australia",
                runs=0,
                wickets=0,
                legal_balls=0,
                overs_limit=50,
            ),
            dict(
                id="upcoming-men-test",
                title="India vs Australia — 1st Test (5 Days)",
                category="men",
                venue="Eden Gardens, Kolkata",
                scheduled_time="Fri, 9:30 AM",
                team_a="India",
                team_b="Australia",
                team_a_short="IND",
                team_b_short="AUS",
                status="upcoming",
                current_innings=1,
                batting_team="India",
                bowling_team="Australia",
                runs=0,
                wickets=0,
                legal_balls=0,
                overs_limit=90,
            ),
            dict(
                id="upcoming-men-ipl",
                title="Mumbai Indians vs Chennai Super Kings — IPL T20",
                category="men",
                venue="Wankhede Stadium, Mumbai",
                scheduled_time="Sat, 7:30 PM",
                team_a="Mumbai Indians",
                team_b="Chennai Super Kings",
                team_a_short="MI",
                team_b_short="CSK",
                status="upcoming",
                current_innings=1,
                batting_team="Mumbai Indians",
                bowling_team="Chennai Super Kings",
                runs=0,
                wickets=0,
                legal_balls=0,
                overs_limit=20,
            ),
            dict(
                id="upcoming-women-odi",
                title="India Women vs Australia Women — 1st ODI (50 Overs)",
                category="women",
                venue="Wankhede Stadium, Mumbai",
                scheduled_time="Tomorrow, 1:30 PM",
                team_a="India Women",
                team_b="Australia Women",
                team_a_short="IND-W",
                team_b_short="AUS-W",
                status="upcoming",
                current_innings=1,
                batting_team="India Women",
                bowling_team="Australia Women",
                runs=0,
                wickets=0,
                legal_balls=0,
                overs_limit=50,
            ),
            dict(
                id="ended-men-1",
                title="Australia vs India — Previous T20I (Sample Result)",
                category="men",
                venue="MCG, Melbourne",
                scheduled_time="Yesterday",
                team_a="Australia",
                team_b="India",
                team_a_short="AUS",
                team_b_short="IND",
                status="completed",
                current_innings=2,
                batting_team="India",
                bowling_team="Australia",
                runs=186,
                wickets=4,
                legal_balls=116,
                overs_limit=20,
                target=183,
                first_innings_runs=182,
                first_innings_wickets=7,
                first_innings_balls=120,
                result_summary="India won by 6 wickets",
            ),
            dict(
                id="ended-women-1",
                title="Australia Women vs India Women — Previous T20I (Sample Result)",
                category="women",
                venue="SCG, Sydney",
                scheduled_time="Yesterday",
                team_a="Australia Women",
                team_b="India Women",
                team_a_short="AUS-W",
                team_b_short="IND-W",
                status="completed",
                current_innings=2,
                batting_team="India Women",
                bowling_team="Australia Women",
                runs=158,
                wickets=6,
                legal_balls=118,
                overs_limit=20,
                target=155,
                first_innings_runs=154,
                first_innings_wickets=5,
                first_innings_balls=120,
                result_summary="India Women won by 4 wickets",
            ),
            # Additional Upcoming Men's
            dict(
                id="upcoming-men-t20-2",
                title="India vs England — 1st T20I",
                category="men",
                venue="MA Chidambaram Stadium, Chennai",
                scheduled_time="Next Week, 7:00 PM",
                team_a="India",
                team_b="England",
                team_a_short="IND",
                team_b_short="ENG",
                status="upcoming",
                current_innings=1,
                batting_team="India",
                bowling_team="England",
                overs_limit=20,
            ),
            dict(
                id="upcoming-men-ipl-2",
                title="Royal Challengers Bengaluru vs Kolkata Knight Riders — IPL T20",
                category="men",
                venue="M. Chinnaswamy Stadium, Bengaluru",
                scheduled_time="Sun, 7:30 PM",
                team_a="Royal Challengers Bengaluru",
                team_b="Kolkata Knight Riders",
                team_a_short="RCB",
                team_b_short="KKR",
                status="upcoming",
                current_innings=1,
                batting_team="Royal Challengers Bengaluru",
                bowling_team="Kolkata Knight Riders",
                overs_limit=20,
            ),
            # Additional Completed Men's (Recently & Months Before)
            dict(
                id="ended-men-recent-odi",
                title="India vs South Africa — 3rd ODI (Recently Completed)",
                category="men",
                venue="Newlands, Cape Town",
                scheduled_time="3 days ago",
                team_a="India",
                team_b="South Africa",
                team_a_short="IND",
                team_b_short="SA",
                status="completed",
                current_innings=2,
                batting_team="South Africa",
                bowling_team="India",
                runs=242,
                wickets=9,
                legal_balls=300,
                overs_limit=50,
                target=288,
                first_innings_runs=287,
                first_innings_wickets=6,
                first_innings_balls=300,
                result_summary="India won by 45 runs",
            ),
            dict(
                id="ended-men-month-test",
                title="India vs New Zealand — 2nd Test (2 Months Ago)",
                category="men",
                venue="M. Chinnaswamy Stadium, Bengaluru",
                scheduled_time="2 months ago",
                team_a="India",
                team_b="New Zealand",
                team_a_short="IND",
                team_b_short="NZ",
                status="completed",
                current_innings=2,
                batting_team="India",
                bowling_team="New Zealand",
                runs=312,
                wickets=7,
                legal_balls=510,
                overs_limit=90,
                target=310,
                first_innings_runs=309,
                first_innings_wickets=10,
                first_innings_balls=540,
                result_summary="India won by 3 wickets",
            ),
            dict(
                id="ended-men-ipl-prev",
                title="Chennai Super Kings vs Mumbai Indians — IPL T20 (3 Months Ago)",
                category="men",
                venue="MA Chidambaram Stadium, Chennai",
                scheduled_time="3 months ago",
                team_a="Chennai Super Kings",
                team_b="Mumbai Indians",
                team_a_short="CSK",
                team_b_short="MI",
                status="completed",
                current_innings=2,
                batting_team="Chennai Super Kings",
                bowling_team="Mumbai Indians",
                runs=198,
                wickets=5,
                legal_balls=117,
                overs_limit=20,
                target=195,
                first_innings_runs=194,
                first_innings_wickets=7,
                first_innings_balls=120,
                result_summary="Chennai Super Kings won by 5 wickets",
            ),
            # Additional Upcoming Women's
            dict(
                id="upcoming-women-t20-2",
                title="India Women vs England Women — 1st T20I",
                category="women",
                venue="Brabourne Stadium, Mumbai",
                scheduled_time="Next Week, 3:30 PM",
                team_a="India Women",
                team_b="England Women",
                team_a_short="IND-W",
                team_b_short="ENG-W",
                status="upcoming",
                current_innings=1,
                batting_team="India Women",
                bowling_team="England Women",
                overs_limit=20,
            ),
            # Additional Completed Women's (Recently & Months Before)
            dict(
                id="ended-women-recent-odi",
                title="India Women vs New Zealand Women — 2nd ODI (Recently Completed)",
                category="women",
                venue="Narendra Modi Stadium, Ahmedabad",
                scheduled_time="4 days ago",
                team_a="India Women",
                team_b="New Zealand Women",
                team_a_short="IND-W",
                team_b_short="NZ-W",
                status="completed",
                current_innings=2,
                batting_team="India Women",
                bowling_team="New Zealand Women",
                runs=234,
                wickets=4,
                legal_balls=282,
                overs_limit=50,
                target=231,
                first_innings_runs=230,
                first_innings_wickets=8,
                first_innings_balls=300,
                result_summary="India Women won by 6 wickets",
            ),
            dict(
                id="ended-women-month-t20",
                title="India Women vs South Africa Women — 3rd T20I (2 Months Ago)",
                category="women",
                venue="MA Chidambaram Stadium, Chennai",
                scheduled_time="2 months ago",
                team_a="India Women",
                team_b="South Africa Women",
                team_a_short="IND-W",
                team_b_short="SA-W",
                status="completed",
                current_innings=2,
                batting_team="South Africa Women",
                bowling_team="India Women",
                runs=141,
                wickets=8,
                legal_balls=120,
                overs_limit=20,
                target=160,
                first_innings_runs=159,
                first_innings_wickets=5,
                first_innings_balls=120,
                result_summary="India Women won by 18 runs",
            ),
        ]
        for p in presets:
            if not db.query(Match).filter(Match.id == p["id"]).first():
                db.add(Match(**p, source_type="DEMO SIMULATION"))
        db.commit()

    async def _loop(self) -> None:
        while self._running:
            if not self._paused:
                try:
                    await self.generate_next_ball(settings.DEFAULT_MATCH_ID)
                    await self.generate_next_ball("demo-women")
                except Exception as exc:
                    print(f"[Simulator] Error generating ball: {exc}")
            await asyncio.sleep(settings.SIMULATOR_INTERVAL_SECONDS)

    def start(self) -> None:
        if self._task and not self._task.done():
            self._paused = False
            return
        self._running = True
        self._paused = False
        self._task = asyncio.create_task(self._loop())

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        if not self._running:
            self.start()
        else:
            self._paused = False

    async def stop(self) -> None:
        self._running = False
        self._paused = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass


simulator = CricketSimulatorService()
