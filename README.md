# Block Study Space

Block Study Space is a pixel-themed study workspace for reading PDF notes and turning them into interactive learning material. It combines a React/Vite frontend with a FastAPI backend, PostgreSQL or SQLite storage, lightweight keyword passage retrieval, and Sarvam AI for multilingual chat and voice features.

## Features

- User registration and login with cookie-based JWT authentication
- PDF upload, text extraction, scanned-page OCR, and lightweight passage retrieval
- Document-grounded study chat with page references
- Structured AI answers with key points and concise summaries
- Generated quizzes and flashcards
- Speech-to-text and text-to-speech for supported languages
- Browser speech recording and translation API support
- Notes, to-do lists, and a Pomodoro timer
- Light and dark pixel-art themes
- Adjustable study productivity tools and profile settings
- Per-user daily and application-wide Sarvam credit limits
- Optional local music tracks managed by an administrator

## Screenshots

| App view | What it shows |
| --- | --- |
| ![Study dashboard](./docs/screenshots/01-home.png) | The pixel-themed dashboard with music controls, theme switch, profile menu, and study tools. |
| ![Study Buddy chat](./docs/screenshots/02-study-buddy.png) | PDF upload and language-aware Study Buddy chat with suggested prompts. |
| ![Pomodoro timer](./docs/screenshots/03-pomodoro.png) | Focus, break, and custom Pomodoro timer controls. |
| ![To-do lists](./docs/screenshots/04-todo-lists.png) | Multiple study to-do lists with task completion controls. |
| ![Quiz panel](./docs/screenshots/05-quiz.png) | A PDF-based quiz panel that asks the app to generate questions. |
| ![Notes panel](./docs/screenshots/06-notes.png) | Notes, voice recording, and automatic browser saving. |

## Technology

### Frontend

- React 19
- JavaScript and JSX
- Vite 8
- Browser local storage
- MediaRecorder and Web Audio APIs

### Backend

- Python 3.11+
- FastAPI
- SQLAlchemy 2
- Alembic
- SQLite or PostgreSQL
- PyMuPDF
- Plain-Python BM25-style passage ranking
- Sarvam AI SDK

## Project structure

```text
block-study-space/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI application and router registration
│   │   ├── config.py        # Environment-based settings
│   │   ├── database.py      # SQLAlchemy setup
│   │   ├── models/          # Database models
│   │   ├── schemas/         # Pydantic request and response models
│   │   ├── routers/         # Authentication and feature endpoints
│   │   ├── services/        # PDF ingestion, retrieval, AI, usage, and tools
│   │   └── prompts/         # Chat, quiz, and flashcard prompts
│   ├── migrations/          # Alembic migrations
│   ├── tests/               # Backend pytest suite
│   └── uploads/             # Uploaded PDF files
├── frontend/
│   └── src/
│       ├── components/      # Shared UI components
│       ├── features/        # Chat, notes, Pomodoro, music, quiz, and auth
│       ├── lib/             # API and browser-storage helpers
│       ├── state/           # Frontend state
│       └── theme/           # Styling and theme tokens
├── docker-compose.yml       # Optional PostgreSQL and backend containers
└── .env.example
```

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer
- npm
- A Sarvam API key for live AI, OCR, transcription, and speech features
- Docker and Docker Compose are optional

## Environment configuration

Copy the example environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Important settings:

| Variable | Purpose |
| --- | --- |
| `SARVAM_API_KEY` | Credentials for live Sarvam AI services |
| `JWT_SECRET` | Secret used to sign authentication cookies; use a long random value |
| `DATABASE_URL` | Database connection. Defaults to the local SQLite database |
| `FRONTEND_ORIGIN` | Allowed frontend origin for CORS |
| `DAILY_CREDIT_LIMIT` | Estimated credit allowance per user per day |
| `TOTAL_CREDIT_LIMIT` | Estimated application-wide credit allowance |
| `VITE_API_URL` | Frontend backend URL, normally `http://localhost:8000` |

Credit limits are estimated from configured token, OCR, translation, and audio rates; they are not exact billing calculations.

## Local setup

### 1. Start the backend

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```bash
# macOS/Linux
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies and initialize the database:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

The backend is available at `http://localhost:8000`, with interactive API documentation at `http://localhost:8000/docs`.

### 2. Start the frontend

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`. Use `localhost`, rather than `127.0.0.1`, when developing locally.

## Docker setup

Docker Compose starts PostgreSQL, the FastAPI backend, and the production React frontend:

```bash
docker compose up --build
```

Open `http://localhost:8081`. API requests go through `http://localhost:8081/api/`; for example, the health check is `http://localhost:8081/api/health`.

Docker exposes only port `8081` on `127.0.0.1` because port `8080` is occupied by an existing Windows service. PostgreSQL and backend uploads are stored in Docker volumes and remain after container restarts. The backend runs database migrations before starting.

Copy `.env.example` to `.env` and keep secrets in the root `.env`. Docker reads this file but does not copy it into an image.

### Docker file guide

- `docker-compose.yml` starts the PostgreSQL, backend, and frontend containers and connects them to persistent volumes.
- `backend/Dockerfile` creates the lightweight Python API image.
- `backend/.dockerignore` prevents local database, secret, cache, and upload files from being sent to Docker.
- `frontend/Dockerfile` builds the React app in Node, then copies the built files into nginx.
- `frontend/nginx.conf` serves the React app and forwards `/api/*` requests to the backend.
- `frontend/.dockerignore` prevents local frontend environment files, dependencies, and build output from being sent to Docker.
- `.dockerignore` excludes local secrets and generated files from the Docker build context.

## Public deployment

The recommended deployment keeps the frontend and backend separate:

- Deploy the `frontend/` folder to Vercel.
- Deploy the `backend/` Docker service to Render.
- Use Neon or another hosted PostgreSQL database for `DATABASE_URL`.

Configure the Vercel frontend project with:

```text
Root Directory: frontend
Framework: Vite
Build Command: npm run build
Output Directory: dist
Environment variable: VITE_API_URL=/api
```

Vercel proxies `/api/*` to the Render backend. The public proxy rewrite is:

```text
/api/:path* -> https://block-study-space.onrender.com/:path*
```

Configure these variables on Render:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Hosted PostgreSQL connection string |
| `JWT_SECRET` | Secret used to sign login cookies |
| `SARVAM_API_KEY` | Live Sarvam API credential |
| `FRONTEND_ORIGIN` | Public Vercel frontend URL |
| `DAILY_CREDIT_LIMIT` | Daily estimated usage limit |
| `TOTAL_CREDIT_LIMIT` | Application-wide estimated usage limit |

Render should use the Dockerfile in `backend/`, expose port `8000`, and run migrations automatically before Uvicorn starts.

## Using the application

1. Create an account or sign in.
2. Upload a PDF from the Study Buddy panel.
3. Wait for processing and indexing to finish.
4. Ask questions, generate quizzes or flashcards, or use voice input.
5. Add study actions to notes and to-do lists.
6. Use the Pomodoro timer and moveable panels to organize the workspace.

PDF text is retrieved with lightweight keyword ranking, so uploads do not download or load a local embedding model.

## API overview

| Area | Endpoints |
| --- | --- |
| Authentication | `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me`, `/auth/profile` |
| Documents | `/documents`, `/documents/{id}` |
| Chat | `/chat/{document_id}` |
| Voice | `/voice/transcribe`, `/voice/speak` |
| Translation | `/translate` |
| Quizzes | `/quizzes` |
| Flashcards | `/flashcards`, `/flashcards/due`, `/flashcards/{id}/review` |
| Notes | `/notes` |
| To-do lists | `/todos` |
| Pomodoro | `/pomodoro` |
| Music | `/tracks` |

The complete request and response specification is available in the FastAPI Swagger UI.

## Tests

Backend tests use a temporary SQLite database and do not download an embedding model or spend Sarvam credits.

```bash
cd backend
python -m pytest
```

## Building the frontend

```bash
cd frontend
npm run build
```

This creates the production bundle in `frontend/dist/`. The frontend also supports a single-file preview build:

```bash
npm run build:preview
```

## Administration

Promote an existing user to administrator:

```bash
cd backend
python -m app.make_admin you@example.com
```

Administrators can upload MP3 tracks through `POST /tracks` in the API documentation.

## Current limitations

- Notes and to-do lists are currently persisted primarily in browser local storage; the backend endpoints are available but are not fully wired into the frontend.
- The UI embeds a fixed Spotify playlist; administrator-managed tracks through `/tracks` are not connected to the player yet.
- Chat responses are non-streaming and follow-up prompts do not maintain a full conversational history.
- The UI does not yet expose every backend feature, including translation and flashcard review scheduling.
- Speech output is unavailable for some languages.
- PDF support is limited to PDF files within the configured upload size and page limits.
