"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# Auth Schemas
class UserCreate(BaseModel):
    """User registration schema."""
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    """User response schema."""
    id: int
    email: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""
    refresh_token: str = Field(..., description="Refresh token to exchange for new access token")


class LogoutResponse(BaseModel):
    """Logout response schema."""
    message: str


class TokenData(BaseModel):
    """Token data schema."""
    user_id: Optional[int] = None


# Chat Schemas
class ChatRequest(BaseModel):
    """Chat request schema for SQL queries."""
    message: str = Field(..., description="User question for SQL database")
    thread_id: Optional[str] = Field(default=None, description="Existing thread ID or None for new thread")


class ChatMessageResponse(BaseModel):
    """Chat message response schema."""
    type: str  # 'token', 'done', 'error'
    content: Optional[str] = None
    thread_id: Optional[str] = None


class ChatThreadResponse(BaseModel):
    """Chat thread response schema."""
    thread_id: str
    title: Optional[str]
    message_count: int
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ChatHistoryResponse(BaseModel):
    """Chat history response schema."""
    threads: List[ChatThreadResponse]
    total: int
    page: int
    limit: int


class ChatMessageHistory(BaseModel):
    """Chat message history schema."""
    role: str
    content: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ThreadMessagesResponse(BaseModel):
    """Thread messages response schema."""
    thread_id: str
    messages: List[ChatMessageHistory]
    total: int


# Memory Management Schemas
class DeleteThreadMemoryResponse(BaseModel):
    """Response schema for deleting thread memory."""
    message: str
    thread_id: str
    deleted: dict


class DeleteAllMemoryResponse(BaseModel):
    """Response schema for deleting all user memory."""
    message: str
    deleted: dict

