"""SQL Database service for managing Chinook SQLite database."""
import os
import requests
import pathlib
from langchain_community.utilities import SQLDatabase
from app.core.config import settings


class SQLDatabaseService:
    """Service for managing SQL database connections."""
    
    def __init__(self):
        self.db_path = settings.SQLITE_DB_PATH
        self.db_url = settings.SQLITE_DB_URL
        self._db_instance = None
    
    def ensure_database_exists(self):
        """Download Chinook database if it doesn't exist."""
        local_path = pathlib.Path(self.db_path)
        
        if local_path.exists():
            print(f"{local_path} already exists, skipping download.")
            return
        
        # Download the Chinook database
        url = "https://storage.googleapis.com/benchmarks-artifacts/chinook/Chinook.db"
        
        try:
            print(f"Downloading Chinook database from {url}...")
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                local_path.write_bytes(response.content)
                print(f"Database downloaded and saved as {local_path}")
            else:
                raise Exception(f"Failed to download database. Status code: {response.status_code}")
        except Exception as e:
            print(f"Error downloading database: {e}")
            raise
    
    def get_database(self) -> SQLDatabase:
        """Get or create SQLDatabase instance.
        
        Returns:
            SQLDatabase instance for querying
        """
        if self._db_instance is None:
            # Ensure database file exists
            self.ensure_database_exists()
            
            # Create SQLDatabase instance
            self._db_instance = SQLDatabase.from_uri(self.db_url)
            
            # Print database info for debugging
            print(f"SQLDatabase initialized:")
            print(f"  Dialect: {self._db_instance.dialect}")
            print(f"  Tables: {self._db_instance.get_usable_table_names()}")
        
        return self._db_instance
    
    def get_database_info(self) -> dict:
        """Get information about the SQL database.
        
        Returns:
            Dictionary with database metadata
        """
        db = self.get_database()
        return {
            "dialect": db.dialect,
            "tables": db.get_usable_table_names(),
            "path": self.db_path
        }


# Singleton instance
_sql_db_service = None


def get_sql_db_service() -> SQLDatabaseService:
    """Get or create SQL database service instance."""
    global _sql_db_service
    if _sql_db_service is None:
        _sql_db_service = SQLDatabaseService()
    return _sql_db_service

