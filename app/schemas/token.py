"""Pydantic models for token related schemas."""

from pydantic import BaseModel


class Token(BaseModel):
    """Schema for an access token."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema for token data."""
    username: str | None = None
