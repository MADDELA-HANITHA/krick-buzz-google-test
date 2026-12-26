from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import Ball, Match
from app.schemas.schemas import MatchOut


def format_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def format_ball_badge(ball: Ball) -> str:
    if ball.wicket:
        return "W"
    if ball.extra_type == "wide":
        return f"{ball.extras}Wd" if ball.extras > 1 else "Wd"
    if ball.extra_type == "noball":
        return f"{ball.runs}Nb" if ball.runs > 0 else "Nb"
    if ball.extra_type == "bye":
        return f"{ball.extras}B"
    if ball.extra_type == "legbye":
        return f"{ball.extras}Lb"
    return str(ball.runs)


class ScorecardService:
    """Computes scoreboard, batting, bowling, fall of wickets, and over-by-over stats
    strictly from stored Ball records.
    """

    @staticmethod
    def match_to_out(db: Session, match: Match) -> MatchOut:
        recent = (
            db.query(Ball)
            .filter(Ball.match_id == match.id, Ball.innings == match.current_innings)
            .order_by(Ball.seq.desc())
            .limit(6)
            .all()
        )
        recent_badges = [format_ball_badge(b) for b in reversed(recent)]
        run_rate = round((match.runs / (match.legal_balls / 6.0)), 2) if match.legal_balls > 0 else 0.0
        req_rr = None
        if match.current_innings == 2 and match.target is not None:
            remaining_runs = max(match.target - match.runs, 0)
            remaining_balls = max(match.overs_limit * 6 - match.legal_balls, 0)
            if remaining_balls > 0:
                req_rr = round(remaining_runs / (remaining_balls / 6.0), 2)
            elif remaining_runs == 0:
                req_rr = 0.0

        return MatchOut(
            id=match.id,
            title=match.title,
            category=match.category,
            venue=match.venue,
            scheduled_time=match.scheduled_time,
            team_a=match.team_a,
            team_b=match.team_b,
            team_a_short=match.team_a_short,
            team_b_short=match.team_b_short,
            status=match.status,
            current_innings=match.current_innings,
            batting_team=match.batting_team,
            bowling_team=match.bowling_team,
            runs=match.runs,
            wickets=match.wickets,
            legal_balls=match.legal_balls,
            overs=format_overs(match.legal_balls),
            overs_limit=match.overs_limit,
            run_rate=run_rate,
            target=match.target,
            required_run_rate=req_rr,
            first_innings_runs=match.first_innings_runs,
            first_innings_wickets=match.first_innings_wickets,
            first_innings_balls=match.first_innings_balls,
            result_summary=match.result_summary,
            source_type=match.source_type,
            striker=match.striker,
            non_striker=match.non_striker,
            current_bowler=match.current_bowler,
            recent_balls=recent_badges,
            last_seq=match.last_seq,
            created_at=match.created_at,
            updated_at=match.updated_at,
        )

    @staticmethod
    def build_scorecard(db: Session, match: Match, innings: int | None = None) -> dict[str, Any]:
        target_innings = innings if innings in (1, 2) else match.current_innings
        balls = (
            db.query(Ball)
            .filter(Ball.match_id == match.id, Ball.innings == target_innings)
            .order_by(Ball.seq.asc())
            .all()
        )

        batting: dict[str, dict[str, Any]] = {}
        bowling: dict[str, dict[str, Any]] = {}
        fall_of_wickets: list[dict[str, Any]] = []
        overs_map: dict[int, list[Ball]] = defaultdict(list)

        total_runs = 0
        total_wickets = 0
        total_legal = 0
        extras_breakdown = {"wide": 0, "noball": 0, "bye": 0, "legbye": 0, "total": 0}

        for b in balls:
            total_runs += b.total_runs_ball
            if b.is_legal:
                total_legal += 1
            if b.extra_type in extras_breakdown:
                extras_breakdown[b.extra_type] += b.extras
                extras_breakdown["total"] += b.extras

            # Batting
            bat = batting.setdefault(
                b.batter,
                {"player": b.batter, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "out": False, "dismissal": "not out"},
            )
            if b.extra_type != "wide":
                bat["balls"] += 1
            bat["runs"] += b.runs
            if b.runs == 4:
                bat["fours"] += 1
            elif b.runs == 6:
                bat["sixes"] += 1

            # Bowling
            bowl = bowling.setdefault(
                b.bowler,
                {
                    "player": b.bowler,
                    "legal_balls": 0,
                    "runs": 0,
                    "wickets": 0,
                    "wides": 0,
                    "noballs": 0,
                    "maidens": 0,
                    "overs_detail": defaultdict(lambda: {"runs": 0, "wickets": 0}),
                },
            )
            if b.is_legal:
                bowl["legal_balls"] += 1
            ball_bowler_runs = b.total_runs_ball if b.extra_type in ("wide", "noball") else b.runs
            bowl["runs"] += ball_bowler_runs
            bowl["overs_detail"][b.over_number + 1]["runs"] += ball_bowler_runs
            if b.extra_type == "wide":
                bowl["wides"] += 1
            if b.extra_type == "noball":
                bowl["noballs"] += 1

            if b.wicket:
                total_wickets += 1
                dismissed = b.dismissed_batter or b.batter
                d_bat = batting.setdefault(
                    dismissed,
                    {"player": dismissed, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "out": True, "dismissal": ""},
                )
                d_bat["out"] = True
                wtype = b.wicket_type or "out"
                if wtype == "caught" and b.fielder:
                    d_bat["dismissal"] = f"c {b.fielder} b {b.bowler}"
                elif wtype == "stumped" and b.fielder:
                    d_bat["dismissal"] = f"st {b.fielder} b {b.bowler}"
                elif wtype == "run out":
                    d_bat["dismissal"] = f"run out ({b.fielder})" if b.fielder else "run out"
                elif wtype == "caught behind" and b.fielder:
                    d_bat["dismissal"] = f"c †{b.fielder} b {b.bowler}"
                else:
                    d_bat["dismissal"] = f"{wtype} b {b.bowler}"
                d_bat["wicket_type"] = wtype
                d_bat["bowler"] = b.bowler if wtype != "run out" else None
                d_bat["fielder"] = b.fielder
                if wtype != "run out":
                    bowl["wickets"] += 1
                    bowl["overs_detail"][b.over_number + 1]["wickets"] += 1
                fall_of_wickets.append(
                    {
                        "wicket": total_wickets,
                        "runs": total_runs,
                        "over": format_overs(total_legal),
                        "player": dismissed,
                    }
                )

            overs_map[b.over_number].append(b)

        batting_list = []
        for b in batting.values():
            sr = round((b["runs"] / b["balls"]) * 100.0, 2) if b["balls"] > 0 else 0.0
            batting_list.append({**b, "strike_rate": sr})

        bowling_list = []
        for b in bowling.values():
            econ = round(b["runs"] / (b["legal_balls"] / 6.0), 2) if b["legal_balls"] > 0 else 0.0
            over_by_over = [
                {"over": ov_num, "runs": stats["runs"], "wickets": stats["wickets"]}
                for ov_num, stats in sorted(b["overs_detail"].items())
            ]
            bowling_list.append(
                {
                    "player": b["player"],
                    "overs": format_overs(b["legal_balls"]),
                    "maidens": b["maidens"],
                    "runs": b["runs"],
                    "wickets": b["wickets"],
                    "economy": econ,
                    "wides": b["wides"],
                    "noballs": b["noballs"],
                    "over_by_over": over_by_over,
                }
            )

        over_summaries = []
        cum_runs = 0
        cum_wkts = 0
        for over_num in sorted(overs_map.keys()):
            o_balls = overs_map[over_num]
            o_runs = sum(x.total_runs_ball for x in o_balls)
            o_wkts = sum(1 for x in o_balls if x.wicket)
            o_extras = sum(x.extras for x in o_balls)
            cum_runs += o_runs
            cum_wkts += o_wkts
            over_summaries.append(
                {
                    "over": over_num + 1,
                    "over_index": over_num,
                    "runs": o_runs,
                    "wickets": o_wkts,
                    "extras": o_extras,
                    "cumulative_score": f"{cum_runs}/{cum_wkts}",
                    "cumulative_runs": cum_runs,
                    "run_rate": round(cum_runs / (over_num + 1), 2),
                    "balls": [
                        {
                            "seq": x.seq,
                            "label": format_ball_badge(x),
                            "runs": x.total_runs_ball,
                            "wicket": x.wicket,
                            "commentary": x.commentary,
                            "batter": x.batter,
                            "bowler": x.bowler,
                            "ball_number": x.ball_number,
                            "is_legal": x.is_legal,
                        }
                        for x in o_balls
                    ],
                }
            )

        return {
            "match_id": match.id,
            "innings": target_innings,
            "total_runs": total_runs,
            "total_wickets": total_wickets,
            "overs": format_overs(total_legal),
            "extras": extras_breakdown,
            "batting": batting_list,
            "bowling": bowling_list,
            "fall_of_wickets": fall_of_wickets,
            "over_summaries": over_summaries,
        }
