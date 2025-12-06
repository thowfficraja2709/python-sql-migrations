import os
import json
from typing import List
from src.migrations.model import Migration


class MigrationRegistry:
    """Registry to hold all migrations - works with PyInstaller"""
    _migrations = []
    
    @classmethod
    def register(cls, migration: Migration):
        """Register a migration"""
        cls._migrations.append(migration)
    
    @classmethod
    def get_all(cls) -> List[Migration]:
        """Get all registered migrations"""
        return sorted(cls._migrations, key=lambda m: m.version)
    
    @classmethod
    def clear(cls):
        """Clear all migrations"""
        cls._migrations = []
    
    @classmethod
    def export_to_json(cls, filepath: str):
        """Export migrations to JSON file for PyInstaller"""
        migrations_data = [m.to_dict() for m in cls.get_all()]
        with open(filepath, 'w') as f:
            json.dump(migrations_data, f, indent=2)
    
    @classmethod
    def load_from_json(cls, filepath: str):
        """Load migrations from JSON file"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                migrations_data = json.load(f)
                cls._migrations = [Migration.from_dict(m) for m in migrations_data]

