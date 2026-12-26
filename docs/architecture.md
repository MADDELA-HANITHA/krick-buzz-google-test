# Krikbuzz Live Architecture

```
React + Vite Frontend (Vercel)
        │  REST (Axios + JWT) & WS (/ws?matchId=demo&since=last_seq)
        ▼
FastAPI Backend (Render / Docker)
  ├── AuthenticationService (PBKDF2-SHA256 + JWT)
  ├── CricketSimulatorService (AsyncIO 3s loop, real cricket rules)
  ├── WebSocketManager (match rooms, seq broadcast, missed-ball replay)
  ├── ScorecardService (computed strictly from Ball rows)
  ├── PredictionService (over locking & scoring: 10/3/0 pts)
  ├── LeaderboardService (tie-broken rankings)
  ├── ChatService (5 msgs / 10s rate limit + ModerationService)
  ├── AICommentaryService (optional Groq + deterministic fallback)
  └── MatchAssistantService (DB-grounded + prompt injection guard)
        │
        ▼
PostgreSQL / SQLite (SQLAlchemy ORM)
  ├── users
  ├── matches
  ├── balls (unique: match_id, seq)
  ├── predictions (unique: user_id, match_id, innings, over_number)
  └── chat_messages
```
