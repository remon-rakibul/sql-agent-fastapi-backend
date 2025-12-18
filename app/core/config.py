"""Application configuration using Pydantic Settings."""
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database (PostgreSQL for app metadata and checkpointing)
    DATABASE_URL: str
    
    # SQLite database for SQL queries
    SQLITE_DB_PATH: str = "Chinook.db"
    SQLITE_DB_URL: Optional[str] = None  # Will be auto-generated from SQLITE_DB_PATH
    
    # OpenAI
    OPENAI_API_KEY: str
    
    # JWT Authentication
    SECRET_KEY: str = "your-secret-key-change-in-production"
    REFRESH_SECRET_KEY: Optional[str] = None  # If not set, uses SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # Refresh tokens last 7 days
    
    @staticmethod
    def _is_connection_string(value: str) -> bool:
        """Check if the value is a database connection string (URI).
        
        Args:
            value: The value to check
            
        Returns:
            True if it looks like a connection string, False if it's a file path
        """
        if not value:
            return False
        
        # Common database URI schemes
        connection_schemes = [
            'mssql://', 'mssql+pyodbc://', 'mssql+pymssql://',
            'postgresql://', 'postgresql+psycopg://', 'postgresql+psycopg2://', 'postgresql+psycopg3://', 'postgres://',
            'mysql://', 'mysql+pymysql://', 'mysql+mysqldb://',
            'oracle://', 'oracle+cx_oracle://',
            'sqlite://', 'sqlite+pysqlite://'
        ]
        
        value_lower = value.lower().strip()
        return any(value_lower.startswith(scheme) for scheme in connection_schemes)
    
    def __init__(self, **kwargs):
        """Initialize settings with validation."""
        super().__init__(**kwargs)
        
        # Auto-generate SQLITE_DB_URL from SQLITE_DB_PATH if not provided
        if self.SQLITE_DB_URL is None:
            # Check if SQLITE_DB_PATH is a connection string or file path
            if self._is_connection_string(self.SQLITE_DB_PATH):
                # It's a connection string, use it directly
                self.SQLITE_DB_URL = self.SQLITE_DB_PATH
            else:
                # It's a file path, generate SQLite URI
                self.SQLITE_DB_URL = f"sqlite:///{self.SQLITE_DB_PATH}"
        
        # Use SECRET_KEY for refresh token if REFRESH_SECRET_KEY not provided
        if self.REFRESH_SECRET_KEY is None:
            self.REFRESH_SECRET_KEY = self.SECRET_KEY
        
        # Warn if using default secret key in production
        if self.SECRET_KEY == "your-secret-key-change-in-production" and not self.DEBUG:
            import warnings
            warnings.warn(
                "SECRET_KEY is set to default value. This is insecure for production! "
                "Please set a strong SECRET_KEY in your environment variables.",
                UserWarning
            )
    
    # Application
    APP_NAME: str = "SQL Agent API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # SQL Query Settings
    SQL_TOP_K: int = 5  # Default number of results to return
    
    class Config:
        # Look for .env file: first in current directory, then in parent
        # config.py is at: sql-agent-fastapi-backend/app/core/config.py
        # So parent.parent.parent = sql-agent-fastapi-backend/
        _config_file = Path(__file__).resolve()
        _project_root = _config_file.parent.parent.parent  # sql-agent-fastapi-backend/
        _env_in_project = _project_root / ".env"
        _env_in_cwd = Path(".env")
        
        # Use absolute path to .env file if it exists in project root
        if _env_in_project.exists():
            env_file = str(_env_in_project)
        elif _env_in_cwd.exists():
            env_file = str(_env_in_cwd.resolve())
        else:
            env_file = ".env"  # Fallback - pydantic will look in CWD
        
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()

