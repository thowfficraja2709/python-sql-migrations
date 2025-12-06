from src.migrations.manager import AsyncMigrationManager
from src.migrations.registry import MigrationRegistry
from src.migrations.logger import get_migration_logger


logger = get_migration_logger()


async def run_migrations_command():
    """Run all migrations - safe wrapper"""
    try:
        manager = AsyncMigrationManager()
        
        if not manager.is_initialized:
            logger.warning("Migration system not available, skipping migrations")
            return
        
        migrations = MigrationRegistry.get_all()
        await manager.run_migrations(migrations)
        await manager.close()
        
    except Exception as e:
        logger.error(f"Error in run_migrations_command: {e}")
        # Don't raise - let app continue


async def migration_status_command():
    """Get migration status - safe wrapper"""
    try:
        manager = AsyncMigrationManager()
        
        if not manager.is_initialized:
            return {
                "error": "Migration system not available",
                "current_version": 0,
                "latest_version": 0
            }
        
        migrations = MigrationRegistry.get_all()
        status = await manager.get_migration_status(migrations)
        await manager.close()
        return status
        
    except Exception as e:
        logger.error(f"Error in migration_status_command: {e}")
        return {"error": str(e)}



async def rollback_command():
    """Rollback last migration"""
    manager = AsyncMigrationManager()
    try:
        await manager.rollback_last_migration()
    finally:
        await manager.close()


async def export_migrations_command():
    """Export migrations to JSON file"""
    output_file = "migrations_data.json"
    MigrationRegistry.export_to_json(output_file)
    print(f"✓ Migrations exported to {output_file}")

