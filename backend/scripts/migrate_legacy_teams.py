"""Versioned, idempotent migration to clean legacy fictional demo teams
from backend/krikbuzz.db WITHOUT dropping tables or deleting users.

Usage:
    cd backend
    .\\.venv\\Scripts\\python.exe scripts/migrate_legacy_teams.py
"""
import os
import shutil
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "krikbuzz.db")
BACKUP_PATH = f"{DB_PATH}.pre_migration.backup"
MIGRATION_ID = "001_replace_legacy_fictional_teams"

FICTIONAL_TEAMS = {
    "Neon Strikers",
    "Emerald Titans",
    "Aurora Valkyries",
    "Sapphire Queens",
}


def run_migration(db_path: str = DB_PATH) -> dict:
    if not os.path.exists(db_path):
        return {"status": "skipped", "reason": f"Database not found at {db_path}"}

    if not os.path.exists(BACKUP_PATH):
        shutil.copy2(db_path, BACKUP_PATH)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                id TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        already = cur.execute(
            "SELECT 1 FROM schema_migrations WHERE id = ?", (MIGRATION_ID,)
        ).fetchone()
        if already:
            return {"status": "already_applied", "migration": MIGRATION_ID}

        users_before = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]

        # Reset ONLY the active demo matches if they still carry fictional teams
        for match_id, team_a, team_b, ta_s, tb_s, cat, title, striker, non_striker, bowler in [
            (
                "demo",
                "India",
                "Australia",
                "IND",
                "AUS",
                "men",
                "India vs Australia — T20I (Simulated)",
                "Rohit Sharma",
                "Shubman Gill",
                "Pat Cummins",
            ),
            (
                "demo-women",
                "India Women",
                "Australia Women",
                "IND-W",
                "AUS-W",
                "women",
                "India Women vs Australia Women — T20I (Simulated)",
                "Smriti Mandhana",
                "Shafali Verma",
                "Megan Schutt",
            ),
        ]:
            row = cur.execute(
                "SELECT team_a, team_b FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if row and (row[0] in FICTIONAL_TEAMS or row[1] in FICTIONAL_TEAMS):
                cur.execute("DELETE FROM balls WHERE match_id = ?", (match_id,))
                cur.execute("DELETE FROM predictions WHERE match_id = ?", (match_id,))
                cur.execute(
                    """
                    UPDATE matches
                    SET title = ?, category = ?, team_a = ?, team_b = ?,
                        team_a_short = ?, team_b_short = ?,
                        batting_team = ?, bowling_team = ?,
                        status = 'live', current_innings = 1,
                        runs = 0, wickets = 0, legal_balls = 0,
                        target = NULL, first_innings_runs = NULL,
                        first_innings_wickets = NULL, first_innings_balls = NULL,
                        result_summary = NULL, source_type = 'SIMULATED',
                        striker = ?, non_striker = ?, current_bowler = ?,
                        next_batter_index = 2, bowler_index = 0, last_seq = 0
                    WHERE id = ?
                    """,
                    (title, cat, team_a, team_b, ta_s, tb_s, team_a, team_b, striker, non_striker, bowler, match_id),
                )

        # Archive/clean fictional upcoming/ended matches ONLY if unreferenced by predictions
        fictional_ids = ["upcoming-men-1", "upcoming-women-1", "ended-men-1", "ended-women-1"]
        for fid in fictional_ids:
            pred_count = cur.execute(
                "SELECT COUNT(*) FROM predictions WHERE match_id = ?", (fid,)
            ).fetchone()[0]
            if pred_count == 0:
                cur.execute("DELETE FROM balls WHERE match_id = ?", (fid,))
                cur.execute("DELETE FROM matches WHERE id = ?", (fid,))
            else:
                cur.execute(
                    "UPDATE matches SET source_type = 'LEGACY_ARCHIVED', status = 'archived' WHERE id = ?",
                    (fid,),
                )

        cur.execute(
            "INSERT INTO schema_migrations (id, applied_at) VALUES (?, ?)",
            (MIGRATION_ID, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        users_after = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        assert users_before == users_after, "User count changed unexpectedly!"
        return {
            "status": "applied",
            "migration": MIGRATION_ID,
            "backup": BACKUP_PATH,
            "users_preserved": users_after,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    print(run_migration())
