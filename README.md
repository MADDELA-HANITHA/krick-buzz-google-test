# Krikbuzz Live

**Every Ball. Every Fan. Every Moment. Powered by AI.**

Krikbuzz Live is a full-stack, AI-powered real-time cricket match centre. All match data is generated continuously by our own backend cricket simulator (no external cricket APIs, no scraping, no paid subscriptions) and clearly labelled as **DEMO SIMULATION**.

## Tech Stack
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, React Router, Lucide React, Recharts, Axios, Native WebSockets
- **Backend**: Python 3.11+, FastAPI, SQLAlchemy ORM, Pydantic v2, JWT auth, AsyncIO simulator
- **Database**: PostgreSQL (with SQLite local fallback when `DATABASE_URL` is unset)
- **AI Features**: Optional Groq/Gemini integration with deterministic fallbacks for commentary, Ask the Match (DB-grounded), and chat moderation

## Local Development

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Swagger docs: `http://localhost:8000/docs`

### Frontend
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

## Testing
```bash
cd backend
pytest -v
```

Load testing (Locust):
```bash
locust -f backend/app/tests/locustfile.py --host http://localhost:8000
```

## API Contract
- `GET /api/health`
- `POST /api/auth/signup`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /api/matches`
- `GET /api/matches/{id}`
- `GET /api/matches/{id}/balls?since={seq}`
- `GET /api/matches/{id}/scorecard`
- `POST /api/matches/{id}/predictions`
- `GET /api/matches/{id}/leaderboard`
- `GET /api/matches/{id}/chat`
- `POST /api/matches/{id}/chat` (rate limited: 5 msgs / 10s, HTTP 422 on abusive content)
- `POST /api/matches/{id}/ask`
- `POST /api/matches/{id}/simulate` (Admin only — 403 for fans)
- `GET /api/admin/overview` (Admin only)
- `POST /api/admin/simulator/{action}` (Admin only: `start`, `pause`, `resume`, `ball`, `reset`)
- `WS /ws?matchId=demo&since=0`

## Deployment
- **Frontend**: Vercel (set `VITE_API_URL` and `VITE_WS_URL`)
- **Backend**: Render / Railway / Fly.io using `backend/Dockerfile`
- **Database**: Neon or Supabase PostgreSQL (`DATABASE_URL`)

## Admin Bootstrap
Set `ADMIN_BOOTSTRAP_EMAIL` and `ADMIN_BOOTSTRAP_PASSWORD` in your backend environment. Public signup always creates users with the `fan` role.
