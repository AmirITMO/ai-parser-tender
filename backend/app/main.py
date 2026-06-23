from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, profiles, tenders, monitoring, sources, admin
from app.core.config import settings
from app.core.logging import logger
from app.services.seed import seed_sources
from app.scheduler.jobs import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("starting_app")
    await seed_sources()
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("shutting_down")


app = FastAPI(
    title="Tender Monitoring Agent",
    version="0.1.0",
    lifespan=lifespan,
)

_allowed_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
if settings.app_debug:
    _allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(profiles.router, prefix="/api/profiles", tags=["profiles"])
app.include_router(tenders.router, prefix="/api/tenders", tags=["tenders"])
app.include_router(monitoring.router, prefix="/api/monitoring", tags=["monitoring"])
app.include_router(sources.router, prefix="/api/sources", tags=["sources"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
