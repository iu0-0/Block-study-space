# Block Study Space

## First run (no credits used)
Needs Python 3.11 or newer and Node 20 or newer.

    cp .env.example .env              # Windows: copy .env.example .env

Terminal 1, backend:

    cd backend
    python -m venv .venv
    source .venv/bin/activate         # Windows: .venv\Scripts\activate
    pip install -r requirements.txt   # large: includes PyTorch
    alembic upgrade head
    uvicorn app.main:app --reload --port 8000

Terminal 2, frontend:

    cd frontend
    cp .env.example .env              # Windows: copy .env.example .env
    npm install
    npm run dev

Open http://localhost:5173 (use localhost, not 127.0.0.1) and create an account.
The first PDF upload downloads the embedding model, so it is slow once.
API docs: http://localhost:8000/docs

## Switching Sarvam on
1. Put your key in `.env` as SARVAM_API_KEY.
2. Set SARVAM_FAKE=false and a long random JWT_SECRET.
3. Restart the backend. Test with a small digital PDF first and compare the dashboard with the `usage_log` table.

`DAILY_CREDIT_LIMIT` (per user) and `TOTAL_CREDIT_LIMIT` stop overspending. They work on ESTIMATES.

## Tests (never spend credits)
    cd backend && python -m pytest

## Admin (for adding music)
    cd backend && python -m app.make_admin you@example.com
Then upload an MP3 from http://localhost:8000/docs (POST /tracks).

## Not done yet
- Notes, to-dos and timer are saved in the browser; the frontend does not call /notes, /todos, /pomodoro yet.
- The music player plays a placeholder loop; it does not load /tracks yet.
- No translate button in the UI (POST /translate exists).
- Chat answers arrive all at once (no streaming); follow-up questions do not remember earlier ones.
- Flashcard review dates (/flashcards/{id}/review) are not wired to the UI.
- No per-document suggested questions, rate limiting on sign-in, or HTTPS setup.
