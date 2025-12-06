from src.migrations.registry import MigrationRegistry
from src.migrations.model import Migration

def register_all_migrations():
    """Register all migrations - called on import"""
    
    MigrationRegistry.register(Migration(
        version=1,
        description="Test migration",
        sql="""
            CREATE TABLE `test` (
            `id` int NOT NULL AUTO_INCREMENT,
            `product_code` varchar(50) NOT NULL DEFAULT '',
            PRIMARY KEY (`id`)
            ) ENGINE=InnoDB 
        """
    ))
    
    MigrationRegistry.register(Migration(
        version=2,
        description="Test insert",
        sql="""
            insert into test (product_code) 
            values ('test')
        """
    ))
        
    # Add more migrations here as your schema evolves

