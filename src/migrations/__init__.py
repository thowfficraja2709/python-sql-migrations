"""
Migration system module
Loads migrations and exports core classes
"""
from .manager import AsyncMigrationManager
from .model import Migration
from .registry import MigrationRegistry
from .logger import get_migration_logger
from .migrations import register_all_migrations


MigrationRegistry.clear()

# Register migrations 
register_all_migrations()


# Export core classes for external use
__all__ = [
    "AsyncMigrationManager",
    "Migration",
    "MigrationRegistry",
    "get_migration_logger",
]

