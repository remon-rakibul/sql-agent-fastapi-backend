"""SQL Database service for managing SQL database connections."""
import os
import requests
import pathlib
from langchain_community.utilities import SQLDatabase
from sqlalchemy import create_engine
from app.core.config import settings


class SQLDatabaseService:
    """Service for managing SQL database connections.
    
    Supports multiple database types including SQLite, MSSQL, PostgreSQL, MySQL, etc.
    Can connect to either local SQLite files or live databases via connection strings.
    """
    
    def __init__(self):
        self.db_path = settings.SQLITE_DB_PATH
        self.db_url = settings.SQLITE_DB_URL
        self._db_instance = None
    
    def is_sqlite(self) -> bool:
        """Check if the database URL is SQLite.
        
        Returns:
            True if using SQLite, False otherwise
        """
        return self.db_url and self.db_url.lower().startswith("sqlite://")
    
    def ensure_database_exists(self):
        """Ensure database is available.
        
        For SQLite: Downloads Chinook database if it doesn't exist.
        For other databases: Skips download and connects directly.
        """
        # Skip download for non-SQLite databases (connection strings)
        if not self.is_sqlite():
            # Extract server info for logging (hide credentials)
            if '@' in self.db_url:
                server_info = self.db_url.split('@')[1].split('/')[0] if '@' in self.db_url else self.db_url
                print(f"Connecting to live database: {server_info}")
            else:
                print(f"Connecting to database: {self.db_url.split('://')[0]}://...")
            return
        
        # For SQLite, check if file exists and download if needed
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
            
            # Configure engine arguments for better connection handling
            engine_args = {}
            
            # For MSSQL and other remote databases, configure connection pool and timeouts
            if not self.is_sqlite():
                engine_args = {
                    "pool_pre_ping": True,  # Verify connections before using (critical for MSSQL)
                    "pool_size": 3,  # Smaller pool to avoid stale connections
                    "max_overflow": 5,  # Additional connections allowed
                    "pool_recycle": 1800,  # Recycle connections after 30 minutes (prevent stale connections)
                    "pool_reset_on_return": "commit",  # Reset connections on return
                    "echo": False,  # Set to True for SQL query logging
                }
            
            # Create SQLDatabase instance with engine arguments
            if engine_args:
                # Create engine manually to have more control
                engine = create_engine(self.db_url, **engine_args)
                self._db_instance = SQLDatabase(engine)
            else:
                # For SQLite, use simple from_uri
                self._db_instance = SQLDatabase.from_uri(self.db_url)
            
            # Print database info for debugging
            print(f"SQLDatabase initialized:")
            print(f"  Dialect: {self._db_instance.dialect}")
            try:
                tables = self._db_instance.get_usable_table_names()
                print(f"  Tables: {len(tables)} tables found")
            except Exception as e:
                print(f"  Warning: Could not list tables: {e}")
        
        return self._db_instance
    
    def reset_connection(self):
        """Reset the database connection.
        
        Useful when connections become stale or timeout.
        """
        if self._db_instance is not None:
            # Close the existing connection
            try:
                if hasattr(self._db_instance, '_engine'):
                    self._db_instance._engine.dispose(close=True)
            except Exception:
                pass
            self._db_instance = None
        # Next call to get_database() will create a new connection
    
    def get_database_info(self) -> dict:
        """Get information about the SQL database.
        
        Returns:
            Dictionary with database metadata including dialect, tables, and connection info
        """
        db = self.get_database()
        info = {
            "dialect": db.dialect,
            "tables": db.get_usable_table_names(),
        }
        
        # Include path for SQLite, URL (sanitized) for other databases
        if self.is_sqlite():
            info["path"] = self.db_path
        else:
            # Sanitize URL by hiding credentials
            if '@' in self.db_url:
                parts = self.db_url.split('@')
                scheme = parts[0].split('://')[0]
                server_info = parts[1]
                info["url"] = f"{scheme}://***@{server_info}"
            else:
                info["url"] = self.db_url.split('://')[0] + "://***"
        
        return info


# Singleton instance
_sql_db_service = None


def get_sql_db_service() -> SQLDatabaseService:
    """Get or create SQL database service instance."""
    global _sql_db_service
    if _sql_db_service is None:
        _sql_db_service = SQLDatabaseService()
    return _sql_db_service

