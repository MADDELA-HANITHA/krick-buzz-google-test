"""Idempotent Cricsheet JSON historical match importer.

Usage:
    cd backend
    .\\.venv\\Scripts\\python.exe scripts/import_cricsheet.py --dir data/cricsheet

Download official Cricsheet JSON datasets from:
    https://cricsheet.org/downloads/
        - IPL, WPL, Men's/Women's T20I, ODI, and Test JSON archives.

This script NEVER fabricates missing players, matches, scores, or statistics.
If the directory does not exist or contains no JSON files, it reports that clearly.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database.session import SessionLocal, init_db
from app.models.models import Ball, Match


def import_cricsheet_dir(data_dir: str) -> dict:
    if not os.path.isdir(data_dir):
        return {
            "status": "no_dataset",
            "message": f"Dataset directory '{data_dir}' not found. Download JSON archives from https://cricsheet.org/downloads/ and re-run.",
            "imported": 0,
            "skipped": 0,
        }

    files = sorted(glob.glob(os.path.join(data_dir, "*.json")))
    if not files:
        return {
            "status": "empty_dataset",
            "message": f"No Cricsheet .json files found in '{data_dir}'.",
            "imported": 0,
            "skipped": 0,
        }

    init_db()
    db = SessionLocal()
    imported = 0
    skipped = 0
    try:
        for path in files:
            match_id = f"cricsheet-{os.path.splitext(os.path.basename(path))[0]}"
            if db.query(Match).filter(Match.id == match_id).first():
                skipped += 1
                continue

            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)

            info = data.get("info", {})
            teams = info.get("teams", [])
            if len(teams) < 2:
                skipped += 1
                continue

            gender = info.get("gender", "male")
            category = "women" if gender == "female" else "men"
            match_type = info.get("match_type", "T20")
            venue = info.get("venue", "Unknown Venue")
            dates = info.get("dates", [])
            scheduled_time = dates[0] if dates else None

            outcome = info.get("outcome", {})
            winner = outcome.get("winner")
            by = outcome.get("by", {})
            if winner and by:
                margin_key = next(iter(by.keys()))
                result_summary = f"{winner} won by {by[margin_key]} {margin_key}"
            elif outcome.get("result"):
                result_summary = outcome["result"]
            else:
                result_summary = "Completed"

            overs_limit = 50 if match_type == "ODI" else (90 if match_type == "Test" else 20)
            match = Match(
                id=match_id,
                title=f"{teams[0]} vs {teams[1]} — {match_type} (Historical)",
                category=category,
                venue=venue,
                scheduled_time=scheduled_time,
                team_a=teams[0],
                team_b=teams[1],
                team_a_short=teams[0][:3].upper(),
                team_b_short=teams[1][:3].upper(),
                status="completed",
                current_innings=1,
                batting_team=teams[0],
                bowling_team=teams[1],
                overs_limit=overs_limit,
                result_summary=result_summary,
                source_type="CRICSHEET_HISTORICAL",
            )
            db.add(match)

            seq = 0
            for inn_idx, inn in enumerate(data.get("innings", []), start=1):
                if inn_idx > 2:
                    break
                for ov in inn.get("overs", []):
                    over_num = ov.get("over", 0)
                    for ball_idx, d in enumerate(ov.get("deliveries", []), start=1):
                        seq += 1
                        runs_obj = d.get("runs", {})
                        extras_obj = d.get("extras", {})
                        extra_type = next(iter(extras_obj.keys()), None)
                        is_legal = extra_type not in ("wides", "noballs")
                        wkts = d.get("wickets", [])
                        wicket = len(wkts) > 0
                        w_info = wkts[0] if wicket else {}
                        fielders = w_info.get("fielders", [])
                        fielder_name = fielders[0].get("name") if fielders else None

                        db.add(
                            Ball(
                                match_id=match_id,
                                seq=seq,
                                innings=inn_idx,
                                over_number=over_num,
                                ball_number=ball_idx,
                                batter=d.get("batter", "Unknown"),
                                bowler=d.get("bowler", "Unknown"),
                                runs=runs_obj.get("batter", 0),
                                extras=runs_obj.get("extras", 0),
                                extra_type=(
                                    "wide" if extra_type == "wides" else
                                    "noball" if extra_type == "noballs" else
                                    "legbye" if extra_type == "legbyes" else
                                    "bye" if extra_type == "byes" else None
                                ),
                                is_legal=is_legal,
                                wicket=wicket,
                                wicket_type=w_info.get("kind"),
                                dismissed_batter=w_info.get("player_out"),
                                fielder=fielder_name,
                                total_runs_ball=runs_obj.get("total", 0),
                                commentary=f"Historical delivery: {d.get('bowler', '')} to {d.get('batter', '')} ({runs_obj.get('total', 0)} run(s)).",
                            )
                        )
            match.last_seq = seq
            db.commit()
            imported += 1
    finally:
        db.close()

    return {"status": "ok", "imported": imported, "skipped": skipped}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import Cricsheet JSON match files")
    parser.add_argument("--dir", default="data/cricsheet", help="Directory containing Cricsheet .json files")
    args = parser.parse_args()
    print(import_cricsheet_dir(args.dir))
