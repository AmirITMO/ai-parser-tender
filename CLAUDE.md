# Tender Monitoring Agent

## Stack
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2
- Frontend: React + TypeScript + Vite
- Bot: aiogram 3
- DB: PostgreSQL 16
- AI: OpenAI API (GPT-4o), switchable via config
- Parsing: httpx + BeautifulSoup4, zeep (SOAP)
- Scheduler: APScheduler
- Logging: structlog
- Deploy: Docker Compose

## Project structure
- `backend/` — FastAPI app, models, sources, AI, dedup, scheduler
- `bot/` — Telegram bot (aiogram 3), communicates with backend via HTTP
- `frontend/` — React web cabinet

## Running locally
```bash
cp .env.example .env  # fill in values
docker-compose up -d db
cd backend && pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

## Key conventions
- Each data source has its own class in `backend/app/sources/`, inheriting `BaseSource`
- AI model is configured in `.env` (`AI_MODEL`), not hardcoded
- Secrets in `.env` only, never in code
- All API routes under `/api/`
- Structured logging via structlog

## Database migrations
```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Adding a new source
1. Create `backend/app/sources/newsource.py` inheriting `BaseSource`
2. Implement `search()` method
3. Add to `SOURCE_CLASSES` in `backend/app/services/pipeline.py`
4. Add DB record in `backend/app/services/seed.py`
