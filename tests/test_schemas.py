"""Test Pydantic schemas."""
import pytest
from app.models.schemas import ChatRequest, UserCreate, Token


def test_chat_request():
    """Test ChatRequest schema."""
    request = ChatRequest(message="Test query", thread_id=None)
    assert request.message == "Test query"
    assert request.thread_id is None
    
    # Test with thread_id
    request2 = ChatRequest(message="Test", thread_id="thread-123")
    assert request2.thread_id == "thread-123"


def test_user_create():
    """Test UserCreate schema."""
    user = UserCreate(email="test@example.com", password="password123")
    assert user.email == "test@example.com"
    assert user.password == "password123"
    
    # Test validation - password too short
    with pytest.raises(Exception):
        UserCreate(email="test@example.com", password="short")


def test_token():
    """Test Token schema."""
    token = Token(access_token="test_token", token_type="bearer")
    assert token.access_token == "test_token"
    assert token.token_type == "bearer"

