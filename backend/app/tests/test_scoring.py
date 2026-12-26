import asyncio
import os

import pytest

os.environ["DATABASE_URL"] = "sqlite:///./test_scoring.db"
os.environ["SIMULATOR_AUTO_START"] = "false"

from app.database.session import Base, SessionLocal, engine
from app.models.models import Ball, Match
from app.services.scorecard_service import ScorecardService, format_overs
from app.simulator.engine import CricketSimulatorService


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def _sim_ball(sim: CricketSimulatorService, match_id: str, **outcome):
    base = {
        "runs": 0,
        "extras": 0,
        "extra_type": None,
        "is_legal": True,
        "wicket": False,
        "wicket_type": None,
    }
    base.update(outcome)
    return asyncio.run(sim.generate_next_ball(match_id=match_id, forced_outcome=base))


def test_legal_and_illegal_deliveries_and_overs():
    sim = CricketSimulatorService()
    db = SessionLocal()
    try:
        sim.ensure_demo_match(db, "m-score")
    finally:
        db.close()

    # Ball 1: dot ball
    _sim_ball(sim, "m-score", runs=0)
    # Ball 2: single (rotates strike)
    _sim_ball(sim, "m-score", runs=1)
    # Wide (NOT legal, +1 extra)
    _sim_ball(sim, "m-score", extras=1, extra_type="wide", is_legal=False)
    # No-ball with 4 (NOT legal, +1 extra + 4 batter runs)
    _sim_ball(sim, "m-score", runs=4, extras=1, extra_type="noball", is_legal=False)
    # Ball 3: double
    _sim_ball(sim, "m-score", runs=2)
    # Ball 4: triple (rotates strike)
    _sim_ball(sim, "m-score", runs=3)
    # Ball 5: four
    _sim_ball(sim, "m-score", runs=4)
    # Ball 6: six -> completes Over 1
    _sim_ball(sim, "m-score", runs=6)

    db = SessionLocal()
    try:
        match = db.query(Match).filter(Match.id == "m-score").first()
        assert match.legal_balls == 6
        assert format_overs(match.legal_balls) == "1.0"
        # Total: 0 + 1 + 1(wd) + 5(nb+4) + 2 + 3 + 4 + 6 = 22
        assert match.runs == 22

        sc = ScorecardService.build_scorecard(db, match)
        assert sc["total_runs"] == 22
        assert sc["overs"] == "1.0"
        assert sc["extras"]["wide"] == 1
        assert sc["extras"]["noball"] == 1
        assert sc["extras"]["total"] == 2
        assert len(sc["over_summaries"]) == 1
        assert sc["over_summaries"][0]["runs"] == 22
    finally:
        db.close()


def test_byes_legbyes_excluded_from_bowler_runs():
    sim = CricketSimulatorService()
    db = SessionLocal()
    try:
        sim.ensure_demo_match(db, "m-extras")
    finally:
        db.close()

    _sim_ball(sim, "m-extras", extras=2, extra_type="bye", is_legal=True)
    _sim_ball(sim, "m-extras", extras=1, extra_type="legbye", is_legal=True)

    db = SessionLocal()
    try:
        match = db.query(Match).filter(Match.id == "m-extras").first()
        sc = ScorecardService.build_scorecard(db, match)
        assert sc["total_runs"] == 3
        assert sc["extras"]["bye"] == 2
        assert sc["extras"]["legbye"] == 1
        # Bowler conceded runs must EXCLUDE byes and leg-byes
        assert sc["bowling"][0]["runs"] == 0
        assert sc["bowling"][0]["economy"] == 0.0
    finally:
        db.close()


def test_dismissals_fielder_and_run_out_not_credited_to_bowler():
    sim = CricketSimulatorService()
    db = SessionLocal()
    try:
        sim.ensure_demo_match(db, "m-wkts")
    finally:
        db.close()

    _sim_ball(sim, "m-wkts", wicket=True, wicket_type="bowled")
    _sim_ball(sim, "m-wkts", wicket=True, wicket_type="caught")
    _sim_ball(sim, "m-wkts", wicket=True, wicket_type="lbw")
    _sim_ball(sim, "m-wkts", wicket=True, wicket_type="stumped")
    _sim_ball(sim, "m-wkts", wicket=True, wicket_type="run out")

    db = SessionLocal()
    try:
        match = db.query(Match).filter(Match.id == "m-wkts").first()
        sc = ScorecardService.build_scorecard(db, match)
        assert sc["total_wickets"] == 5
        # Run out is NOT credited to the bowler -> bowler has 4 wickets
        assert sc["bowling"][0]["wickets"] == 4
        assert len(sc["fall_of_wickets"]) == 5

        dismissals = [b["dismissal"] for b in sc["batting"] if b["out"]]
        assert any("bowled b " in d for d in dismissals)
        assert any(d.startswith("c ") and " b " in d for d in dismissals)
        assert any("lbw b " in d for d in dismissals)
        assert any(d.startswith("st ") and " b " in d for d in dismissals)
        assert any(d.startswith("run out (") for d in dismissals)
    finally:
        db.close()


def test_independent_matches_and_innings_isolation():
    sim = CricketSimulatorService()
    db = SessionLocal()
    try:
        sim.ensure_demo_match(db, "match-1")
        sim.ensure_demo_match(db, "match-2")
    finally:
        db.close()

    _sim_ball(sim, "match-1", runs=6)
    _sim_ball(sim, "match-2", runs=1)

    db = SessionLocal()
    try:
        m1 = db.query(Match).filter(Match.id == "match-1").first()
        m2 = db.query(Match).filter(Match.id == "match-2").first()
        sc1 = ScorecardService.build_scorecard(db, m1)
        sc2 = ScorecardService.build_scorecard(db, m2)
        assert sc1["total_runs"] == 6
        assert sc2["total_runs"] == 1
        assert db.query(Ball).filter(Ball.match_id == "match-1").count() == 1
        assert db.query(Ball).filter(Ball.match_id == "match-2").count() == 1
    finally:
        db.close()
