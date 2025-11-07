"""Pydantic models for Candidate related schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, HttpUrl

from app.schemas.message import Message


# Shared properties
class CandidateBase(BaseModel):
    """Base schema for candidate with common fields."""
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    current_position: Optional[str] = Field(None, max_length=255)
    current_company: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    platform: str = Field(..., max_length=50)
    platform_id: Optional[str] = Field(None, max_length=255)
    profile_url: Optional[HttpUrl] = None
    status: Optional[str] = Field("new", max_length=50)


# Properties to receive on candidate creation
class CandidateCreate(CandidateBase):
    """Schema for creating a new candidate."""
    email: EmailStr


# Properties to receive on candidate update
class CandidateUpdate(CandidateBase):
    """Schema for updating a candidate."""
    pass


# Properties shared by models stored in DB
class CandidateInDBBase(CandidateBase):
    """Base schema for candidate in database."""
    id: int
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Properties to return to client
class Candidate(CandidateInDBBase):
    """Schema for returning a candidate to the client."""
    messages: List[Message] = []


# Properties stored in DB
class CandidateInDB(CandidateInDBBase):
    """Schema for candidate in database."""
    pass
