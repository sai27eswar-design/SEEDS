"""FastAPI entrypoint for SEEDS."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import admin_mongo as admin
from app.api.v1 import ai_mongo as ai
from app.api.v1 import labs_mongo as labs
from app.api.v1 import notifications_mongo as notifications
from app.api.v1 import partners_mongo as partners
from app.api.v1 import projects_mongo as projects
from app.api.v1 import auth_mongo as auth
from app.core.config import get_settings
from app.core.database import close_database, connect_database, mongodb_healthcheck
from app.db.seed_mongo import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    try:
        db = connect_database()
        seed_database(db)
    except RuntimeError:
        # Render and local startup remain observable through /health when Atlas is temporarily unavailable.
        pass
    yield
    close_database()


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="Centralized Campus Innovation, Laboratory Resource & Industry Incubation Platform.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(projects.router, prefix=API_PREFIX)
app.include_router(labs.router, prefix=API_PREFIX)
app.include_router(partners.router, prefix=API_PREFIX)
app.include_router(ai.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.get("/health", tags=["System"])
def healthcheck():
    try:
        db = connect_database()
        result = db.command("ping")
        if result.get("ok") == 1:
            return {
                "status": "healthy",
                "app": "SEEDS",
                "database": "MongoDB Atlas",
                "database_status": "connected",
            }
    except Exception:
        pass

    return JSONResponse(
        status_code=503,
        content={
            "status": "unhealthy",
            "app": "SEEDS",
            "database": "MongoDB Atlas",
            "database_status": "disconnected",
        },
    )


@app.get("/", tags=["System"])
def root():
    health = mongodb_healthcheck()
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "database": "MongoDB Atlas" if health["status"] == "ok" else "unavailable",
        "docs": "/docs",
        "health": "/health",
    }
