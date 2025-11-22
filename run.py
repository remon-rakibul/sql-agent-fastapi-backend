"""Run the FastAPI application."""
import uvicorn
import os
from pathlib import Path

if __name__ == "__main__":
    # Control reload via RELOAD env var (default: true for development)
    reload = os.getenv("RELOAD", "true").lower() == "true"
    
    # Get the directory containing this script
    base_dir = Path(__file__).parent.resolve()
    app_dir = base_dir / "app"
    
    # Use absolute path and ensure it exists
    app_dir_str = str(app_dir.resolve())
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=reload,
        reload_dirs=[app_dir_str] if reload else None,
        reload_includes=["*.py"],
        reload_excludes=[
            "**/__pycache__/**",
            "**/*.pyc", "**/*.pyo", "**/*.pyd",
            "**/*.egg-info/**",
            "**/.pytest_cache/**", "**/.mypy_cache/**",
            "**/venv/**", "**/env/**", "**/.venv/**",
            "**/alembic/versions/**",
            "**/tests/**",
            "**/*.md", "**/*.txt", "**/*.log",
        ]
    )

