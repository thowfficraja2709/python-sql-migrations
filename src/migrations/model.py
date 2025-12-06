import hashlib


class Migration:
    """Single migration definition"""
    def __init__(self, version: int, description: str, sql: str):
        self.version = version
        self.description = description
        self.sql = sql
        self.checksum = hashlib.md5(sql.encode()).hexdigest()
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "version": self.version,
            "description": self.description,
            "sql": self.sql,
            "checksum": self.checksum
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create from dictionary"""
        return cls(
            version=data["version"],
            description=data["description"],
            sql=data["sql"]
        )


