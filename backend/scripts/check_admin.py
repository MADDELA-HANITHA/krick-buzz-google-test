import sqlite3
from app.core.security import verify_password

conn = sqlite3.connect("krikbuzz.db")
row = conn.execute(
    "SELECT email, role, password_hash FROM users WHERE email='admin@krikbuzz.local'"
).fetchone()
print("EMAIL:", row[0])
print("ROLE:", row[1])
print("PASSWORD_MATCHES_123456:", verify_password("123456", row[2]))
conn.close()
