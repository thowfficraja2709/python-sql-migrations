import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from urls import router
from src.migrations.service import run_migrations_command
from src.migrations.logger import get_migration_logger


load_dotenv()
logger_migration = get_migration_logger()

origins = ["*"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup/shutdown using new FastAPI lifespan API."""
    logger_migration.info("=" * 60)
    logger_migration.info("Starting FastAPI Application")
    logger_migration.info("=" * 60)

    try:
        # Fire-and-forget migration task; app won't crash if it fails
        asyncio.create_task(run_migrations_command())
        logger_migration.info("✓ Migration task scheduled")
    except Exception as e:
        logger_migration.error(f"Migration failed during startup: {e}")
        logger_migration.warning("Application will continue without migrations")

    # App runs while we're yielded
    yield

    logger_migration.info("=" * 60)
    logger_migration.info("FastAPI application shutting down")
    logger_migration.info("=" * 60)


app = FastAPI(
    title="FastAPI Sql Migrations",
    description="",
    version="0.0.1",
    lifespan=lifespan,
)

# router included
app.include_router(router, prefix="/sql-migrations")


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import os
    env = os.getenv("ENVIRONMENT", "")

    if env == "Local":
        uvicorn.run("server:app", host="0.0.0.0", port=8000)
    else:
        uvicorn.run("server:app", host="0.0.0.0", port=8000, log_config=None)

