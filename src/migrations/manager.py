from __future__ import annotations

import os
from typing import Optional, List, Dict, Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.migrations.model import Migration
from src.migrations.logger import get_migration_logger


logger = get_migration_logger()


class AsyncMigrationManager:
    """Manages database schema migrations using SQLAlchemy 2.x asyncio APIs."""

    def __init__(self, database_url: Optional[str] = None) -> None:
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[async_sessionmaker[AsyncSession]] = None
        self.is_initialized: bool = False

        try:
            db_url = database_url or os.getenv("DATABASE_URL")

            if not db_url:
                logger.error("DATABASE_URL environment variable is not set!")
                logger.warning("Migration system will be disabled")
                return

            self.database_url = db_url

            # Async engine: let SQLAlchemy choose an async‑safe pool; avoid QueuePool. [web:140]
            self.engine = create_async_engine(
                self.database_url,
                echo=True,
                pool_pre_ping=True,
            )

            # Modern async session factory. [web:139][web:150]
            self.session_factory = async_sessionmaker(
                self.engine,
                expire_on_commit=False,
            )

            self.is_initialized = True
            logger.info("✓ Migration manager initialized successfully")

        except Exception as exc:  # noqa: BLE001 – log and disable
            logger.error(f"Failed to initialize migration manager: {exc}")
            logger.warning("Migration system will be disabled")
            self.is_initialized = False

    # ---------- internal helpers ----------

    def _ensure_ready(self) -> bool:
        if not (self.is_initialized and self.engine and self.session_factory):
            logger.warning("Migration manager not initialized; operation skipped")
            return False
        return True

    # ---------- schema setup ----------

    async def init_migration_table(self) -> None:
        """Create schema_migrations table if it does not exist."""
        if not self._ensure_ready():
            return

        assert self.session_factory is not None

        try:
            async with self.session_factory() as session:
                await session.execute(
                    text(
                        """
                        CREATE TABLE IF NOT EXISTS schema_migrations (
                            version      INTEGER PRIMARY KEY,
                            description  TEXT NOT NULL,
                            checksum     VARCHAR(32) NOT NULL,
                            applied_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            applied_by   VARCHAR(100) DEFAULT 'system'
                        )
                        """
                    )
                )
                await session.commit()
                logger.info("✓ Migration tracking table initialized")
        except Exception as exc:
            logger.error(f"Failed to init migration table: {exc}")
            # Do not raise – migrations are optional

    # ---------- query helpers ----------

    async def get_applied_migrations(self) -> Dict[int, str]:
        """Return {version: checksum} for all applied migrations."""
        if not self._ensure_ready():
            return {}

        assert self.session_factory is not None

        try:
            async with self.session_factory() as session:
                result = await session.execute(
                    text(
                        "SELECT version, checksum "
                        "FROM schema_migrations ORDER BY version"
                    )
                )
                rows = result.all()  # modern 2.x result API. [web:150]
                return {int(version): str(checksum) for version, checksum in rows}
        except Exception as exc:
            logger.error(f"Error fetching applied migrations: {exc}")
            return {}

    # ---------- apply single migration ----------

    async def apply_migration(self, migration: Migration) -> bool:
        """Apply a single migration script inside one transaction."""
        if not self._ensure_ready():
            logger.warning(
                f"Migration manager not initialized; skipping migration {migration.version}"
            )
            return False

        assert self.session_factory is not None

        async with self.session_factory() as session:
            try:
                logger.info("=" * 60)
                logger.info(f"Applying Migration {migration.version}")
                logger.info(f"Description: {migration.description}")
                logger.info("=" * 60)

                statements = [
                    stmt.strip()
                    for stmt in migration.sql.split(";")
                    if stmt.strip()
                ]

                for stmt in statements:
                    logger.debug(f"Executing: {stmt[:120]}...")
                    await session.execute(text(stmt))

                await session.execute(
                    text(
                        """
                        INSERT INTO schema_migrations (version, description, checksum)
                        VALUES (:version, :description, :checksum)
                        """
                    ),
                    {
                        "version": migration.version,
                        "description": migration.description,
                        "checksum": migration.checksum,
                    },
                )

                await session.commit()
                logger.info(f"✓ Migration {migration.version} applied successfully")
                return True

            except Exception as exc:  # noqa: BLE001
                await session.rollback()
                logger.error(f"✗ Migration {migration.version} FAILED: {exc}")
                return False

    # ---------- run all migrations ----------

    async def run_migrations(self, migrations: List[Migration]) -> None:
        """Run all pending migrations in order."""
        if not self._ensure_ready():
            return

        await self.init_migration_table()
        applied = await self.get_applied_migrations()

        logger.info("=" * 60)
        logger.info("DATABASE MIGRATION STATUS")
        logger.info("=" * 60)
        current_version = max(applied.keys()) if applied else 0
        latest_version = max((m.version for m in migrations), default=0)
        logger.info(f"Current Version: {current_version}")
        logger.info(f"Latest Version: {latest_version}")
        logger.info("=" * 60)

        pending_count = 0

        for migration in sorted(migrations, key=lambda m: m.version):
            stored_checksum = applied.get(migration.version)

            if stored_checksum is None:
                if await self.apply_migration(migration):
                    pending_count += 1
            elif stored_checksum != migration.checksum:
                logger.warning(
                    f"⚠ WARNING: Migration {migration.version} checksum mismatch!"
                )
                logger.warning(f"  Expected: {migration.checksum}")
                logger.warning(f"  Found:    {stored_checksum}")

        if pending_count == 0:
            logger.info("✓ Database is up to date. No migrations needed.")
        else:
            logger.info(f"✓ Successfully applied {pending_count} migration(s)")

    # ---------- status & rollback ----------

    async def get_migration_status(self, migrations: List[Migration]) -> Dict[str, Any]:
        """Return a structured view of migration status for APIs/UI."""
        if not self._ensure_ready():
            return {
                "error": "Migration manager not initialized",
                "current_version": 0,
                "latest_version": 0,
                "pending_migrations": [],
                "applied_migrations": [],
            }

        await self.init_migration_table()
        applied = await self.get_applied_migrations()

        current_version = max(applied.keys()) if applied else 0
        latest_version = max((m.version for m in migrations), default=0)

        status: Dict[str, Any] = {
            "current_version": current_version,
            "latest_version": latest_version,
            "pending_migrations": [],
            "applied_migrations": [],
        }

        for migration in sorted(migrations, key=lambda m: m.version):
            info = {
                "version": migration.version,
                "description": migration.description,
                "status": "applied" if migration.version in applied else "pending",
            }

            if migration.version in applied:
                status["applied_migrations"].append(info)
            else:
                status["pending_migrations"].append(info)

        return status

    async def rollback_last_migration(self) -> None:
        """
        Remove the last migration record (metadata only).

        This does NOT revert schema changes – only the tracking row.
        """
        if not self._ensure_ready():
            return

        assert self.session_factory is not None

        try:
            async with self.session_factory() as session:
                result = await session.execute(
                    text(
                        """
                        SELECT version, description
                        FROM schema_migrations
                        ORDER BY version DESC
                        LIMIT 1
                        """
                    )
                )
                row = result.first()

                if not row:
                    logger.info("No migrations to rollback")
                    return

                version, description = row
                logger.warning(f"⚠ Rolling back migration {version}: {description}")
                logger.warning(
                    "Note: This only removes the migration record, not the schema changes!"
                )

                await session.execute(
                    text(
                        "DELETE FROM schema_migrations WHERE version = :version"
                    ),
                    {"version": version},
                )
                await session.commit()
                logger.info(f"✓ Migration {version} record removed")

        except Exception as exc:
            logger.error(f"Error during rollback: {exc}")

    # ---------- lifecycle ----------

    async def close(self) -> None:
        """Dispose the async engine and release connections."""
        if self.engine and self.is_initialized:
            try:
                await self.engine.dispose()
                logger.info("✓ Database connections closed")
            except Exception as exc:
                logger.error(f"Error closing database connections: {exc}")
