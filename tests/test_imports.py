"""Test that all modules can be imported."""
import pytest
import os

# Set test environment variables
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("OPENAI_API_KEY", "sk-test")
os.environ.setdefault("SECRET_KEY", "test-secret-key")


def test_config_imports():
    """Test that config module imports."""
    from app.core.config import settings
    assert settings.APP_NAME == "SQL Agent API"


def test_security_imports():
    """Test that security module imports."""
    from app.core.security import get_password_hash, verify_password
    assert callable(get_password_hash)
    assert callable(verify_password)


def test_models_import():
    """Test that database models import."""
    from app.models.database import User, ChatThread, ChatMessage
    assert User is not None
    assert ChatThread is not None
    assert ChatMessage is not None


def test_schemas_import():
    """Test that Pydantic schemas import."""
    from app.models.schemas import ChatRequest, UserCreate, Token
    assert ChatRequest is not None
    assert UserCreate is not None
    assert Token is not None


def test_services_import():
    """Test that services import."""
    from app.services.sql_db_service import get_sql_db_service
    from app.services.chat_service import get_chat_service
    from app.services.history_service import get_history_service
    assert callable(get_sql_db_service)
    assert callable(get_chat_service)
    assert callable(get_history_service)


def test_workflows_import():
    """Test that workflow modules import."""
    from app.workflows.nodes import create_sql_workflow_nodes
    from app.workflows.sql_graph import build_sql_graph
    assert callable(create_sql_workflow_nodes)
    assert callable(build_sql_graph)


def test_api_imports():
    """Test that API modules import."""
    from app.api.dependencies import get_current_user
    from app.api.v1.router import api_router
    assert callable(get_current_user)
    assert api_router is not None


def test_fastapi_app():
    """Test that FastAPI app can be created."""
    from app.main import app
    assert app is not None
    assert len(app.routes) > 0

