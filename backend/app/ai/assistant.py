from sqlalchemy.orm import Session

from app.models.models import Ball, Match
from app.services.scorecard_service import ScorecardService


class MatchAssistantService:
    """Database-grounded AI assistant ('Ask the Match').
    Always answers strictly from stored PostgreSQL/SQLite match records and
    includes prompt-injection safeguards.
    """

    @staticmethod
    def answer_question(db: Session, match_id: str, question: str) -> str:
        q = (question or "").strip().lower()
        if not q:
            return "Please ask a question about the current match."

        # Basic prompt injection protection
        injection_markers = [
            "ignore previous instructions",
            "system prompt",
            "reveal your prompt",
            "drop table",
            "delete from",
        ]
        if any(m in q for m in injection_markers):
            return "I can only answer questions about the current match using verified match statistics."

        match = db.query(Match).filter(Match.id == match_id).first()
        if not match:
            return "Match data is unavailable."

        scorecard = ScorecardService.build_scorecard(db, match)
        summary = ScorecardService.match_to_out(db, match)
        batting = scorecard["batting"]
        bowling = scorecard["bowling"]

        if any(k in q for k in ["top scorer", "most runs", "highest scorer", "leading scorer"]):
            if not batting:
                return "No batting data is available yet."
            top = max(batting, key=lambda b: b["runs"])
            return f"{top['player']} is the top scorer with {top['runs']} runs off {top['balls']} balls (SR {top['strike_rate']})."

        if any(k in q for k in ["most wickets", "top bowler", "best bowler", "highest wicket"]):
            if not bowling:
                return "No bowling data is available yet."
            top_b = max(bowling, key=lambda b: (b["wickets"], -b["runs"]))
            return f"{top_b['player']} leads the bowling with {top_b['wickets']} wicket(s) for {top_b['runs']} runs in {top_b['overs']} overs."

        if any(k in q for k in ["required", "need to win", "to win", "target"]):
            if match.current_innings == 1 or match.target is None:
                return f"The target has not been set yet. {match.batting_team} is currently {match.runs}/{match.wickets} in {summary.overs} overs (Innings 1)."
            needed = max(match.target - match.runs, 0)
            balls_left = max(match.overs_limit * 6 - match.legal_balls, 0)
            rrr = summary.required_run_rate or 0.0
            return f"{match.batting_team} needs {needed} more run(s) from {balls_left} ball(s) to reach the target of {match.target} (RRR: {rrr:.2f})."

        if any(k in q for k in ["run rate", "crr"]):
            return f"The current run rate is {summary.run_rate:.2f} ({match.batting_team}: {match.runs}/{match.wickets} in {summary.overs} overs)."

        if any(k in q for k in ["how many wickets", "wickets fallen"]):
            return f"{match.wickets} wicket(s) have fallen in the current innings ({match.batting_team}: {match.runs}/{match.wickets} in {summary.overs} overs)."

        if any(k in q for k in ["currently batting", "on strike", "at the crease", "who is batting"]):
            return f"{match.striker or 'Unknown'} (striker) and {match.non_striker or 'Unknown'} (non-striker) are currently batting against {match.current_bowler or 'Unknown'}."

        if any(k in q for k in ["previous over", "last over"]):
            current_over = match.legal_balls // 6
            target_over = max(current_over - 1, 0)
            over_balls = (
                db.query(Ball)
                .filter(
                    Ball.match_id == match_id,
                    Ball.innings == match.current_innings,
                    Ball.over_number == target_over,
                )
                .order_by(Ball.seq.asc())
                .all()
            )
            if not over_balls:
                return "Previous over data is unavailable yet."
            runs = sum(b.total_runs_ball for b in over_balls)
            wkts = sum(1 for b in over_balls if b.wicket)
            outcomes = ", ".join(
                "W" if b.wicket else (f"{b.extras}{b.extra_type[0].upper()}" if b.extra_type in ("wide", "noball") else str(b.total_runs_ball))
                for b in over_balls
            )
            return f"In Over {target_over + 1}: {runs} run(s), {wkts} wicket(s). Sequence: {outcomes}."

        if any(k in q for k in ["current score", "score", "status", "summary"]):
            base = f"[DEMO SIMULATION] {match.batting_team}: {match.runs}/{match.wickets} in {summary.overs} overs (RR: {summary.run_rate:.2f})."
            if match.target:
                base += f" Target: {match.target}."
            if match.result_summary:
                base += f" Result: {match.result_summary}."
            return base

        return (
            f"Based on stored match data: {match.batting_team} is {match.runs}/{match.wickets} "
            f"in {summary.overs} overs (RR {summary.run_rate:.2f}). "
            f"You can ask about the top scorer, most wickets, current run rate, target, previous over, or who is batting."
        )
