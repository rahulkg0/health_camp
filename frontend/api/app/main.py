import os
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    admin,
    analytics,
    audit,
    auth,
    my_portal,
    parent_portal,
    public,
    report_tokens,
    reports,
    screenings,
    students,
    whatsapp,
)
from sqlalchemy import inspect
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.models.models import User
from app.seed import seed_initial_data


STARTUP_ERROR: Optional[str] = None
_DB_READY: bool = False


def init_db() -> None:
    global STARTUP_ERROR, _DB_READY
    if _DB_READY:
        return
    try:
        if inspect(engine).has_table("users"):
            db = SessionLocal()
            try:
                if db.query(User.id).first() is not None:
                    STARTUP_ERROR = None
                    _DB_READY = True
                    return
            finally:
                db.close()
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_initial_data(db)
        finally:
            db.close()
        STARTUP_ERROR = None
        _DB_READY = True
    except Exception as exc:
        STARTUP_ERROR = str(exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Production-ready, privacy-first School Health Camp Management System for 100–300 students. "
        "Supports QR self-registration with pending verification, manual staff registration, "
        "pediatric-safe health screening & clinical review, ReportLab PDF generation, "
        "WhatsApp Cloud API & manual fallback, RBAC, audit logs, and encrypted backups."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def ensure_db_on_vercel(request, call_next):
    if os.getenv("VERCEL") and not _DB_READY and request.url.path != "/api/health":
        init_db()
    return await call_next(request)

app.include_router(auth.router)
app.include_router(public.router)
app.include_router(students.router)
app.include_router(screenings.router)
app.include_router(reports.router)
app.include_router(whatsapp.router)
app.include_router(analytics.router)
app.include_router(audit.router)
app.include_router(admin.router)
app.include_router(parent_portal.router)
app.include_router(report_tokens.router)
app.include_router(my_portal.router)


@app.get("/api/health", tags=["System"])
def health_check() -> dict:
    db_mode = "sqlite_ephemeral" if settings.DATABASE_URL.startswith("sqlite") else "postgresql"
    if STARTUP_ERROR:
        init_db()
    return {
        "status": "degraded" if STARTUP_ERROR else "ok",
        "service": settings.APP_NAME,
        "database": db_mode,
        "startup_error": STARTUP_ERROR,
    }
