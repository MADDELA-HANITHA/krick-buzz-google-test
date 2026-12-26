import sqlite3

conn = sqlite3.connect("krikbuzz.db")
cur = conn.cursor()

before = cur.execute(
    "SELECT id, team_a, team_b, category, current_innings, batting_team, bowling_team, striker, non_striker, current_bowler FROM matches WHERE id='demo-women'"
).fetchone()
print("BEFORE:", before)

cur.execute("DELETE FROM balls WHERE match_id='demo-women'")
cur.execute(
    """
    UPDATE matches
    SET category='women',
        team_a='India Women',
        team_b='Australia Women',
        team_a_short='IND-W',
        team_b_short='AUS-W',
        current_innings=1,
        batting_team='India Women',
        bowling_team='Australia Women',
        runs=0,
        wickets=0,
        legal_balls=0,
        target=NULL,
        first_innings_runs=NULL,
        first_innings_wickets=NULL,
        first_innings_balls=NULL,
        result_summary=NULL,
        status='live',
        striker='Smriti Mandhana',
        non_striker='Shafali Verma',
        current_bowler='Megan Schutt',
        next_batter_index=2,
        bowler_index=0,
        last_seq=0
    WHERE id='demo-women'
    """
)
conn.commit()

after = cur.execute(
    "SELECT id, team_a, team_b, category, current_innings, batting_team, bowling_team, striker, non_striker, current_bowler FROM matches WHERE id='demo-women'"
).fetchone()
print("AFTER:", after)
conn.close()
