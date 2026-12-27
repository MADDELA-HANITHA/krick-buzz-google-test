
import sqlite3
import os
from datetime import datetime
import psycopg
from psycopg import sql

SQLITE_FILE = "krikbuzz.db"
NEON_URL = os.environ.get("NEON_DATABASE_URL")

if not os.path.exists(SQLITE_FILE):
    raise FileNotFoundError("krikbuzz.db not found in backend folder")

if not NEON_URL:
    raise ValueError("NEON_DATABASE_URL is not set")

NEON_URL = NEON_URL.replace("postgresql+psycopg://", "postgresql://")

tables = ["users", "matches", "balls", "predictions", "chat_messages"]
date_columns = {"created_at", "updated_at"}
bool_columns = {"is_legal", "wicket"}

local = sqlite3.connect(SQLITE_FILE)
local.row_factory = sqlite3.Row

total = 0

with psycopg.connect(NEON_URL) as remote:
    with remote.cursor() as cur:
        for table in tables:
            rows = local.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows:
                print(f"{table}: no local records")
                continue

            columns = rows[0].keys()
            inserted = 0

            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING"
            ).format(
                sql.Identifier(table),
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                sql.SQL(", ").join(sql.Placeholder() for _ in columns)
            )

            for row in rows:
                values = []
                for column in columns:
                    value = row[column]

                    if value is not None and column in date_columns:
                        if isinstance(value, str):
                            value = datetime.fromisoformat(
                                value.replace("Z", "+00:00")
                            )

                    if value is not None and column in bool_columns:
                        value = bool(value)

                    values.append(value)

                cur.execute(query, values)
                inserted += cur.rowcount

            print(f"{table}: {inserted} new records merged")
            total += inserted

print(f"\nMerge completed. Total new records: {total}")

local.close()
