"""Test security functions."""
import pytest
from app.core.security import get_password_hash, verify_password, create_access_token, decode_access_token


def test_password_hashing():
    """Test password hashing and verification."""
    password = "test_password_123"
    hashed = get_password_hash(password)
    
    # Hash should be different from original
    assert hashed != password
    
    # Should verify correctly
    assert verify_password(password, hashed) is True
    
    # Should fail with wrong password
    assert verify_password("wrong_password", hashed) is False


def test_jwt_token():
    """Test JWT token creation and decoding."""
    data = {"sub": "123"}
    token = create_access_token(data)
    
    # Token should be a string
    assert isinstance(token, str)
    assert len(token) > 0
    
    # Should decode correctly
    payload = decode_access_token(token)
    assert payload is not None
    assert payload.get("sub") == "123"


def test_invalid_token():
    """Test that invalid tokens are rejected."""
    invalid_token = "invalid_token_string"
    payload = decode_access_token(invalid_token)
    assert payload is None

