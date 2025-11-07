"""Pydantic models for Message related schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class MessageDirection(str, Enum):
    """Message direction enum."""
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageStatus(str, Enum):
    """Message status enum."""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"


# Shared properties
class MessageBase(BaseModel):
    """Base schema for message with common fields."""
    content: str
    direction: MessageDirection
    status: MessageStatus = MessageStatus.PENDING
    platform: str = Field(..., max_length=50)
    platform_message_id: Optional[str] = Field(None, max_length=255)
    is_automated: bool = True


# Properties to receive on message creation
class MessageCreate(MessageBase):
    """Schema for creating a new message."""
    candidate_id: int


# Properties to receive on message update
class MessageUpdate(MessageBase):
    """Schema for updating a message."""
    status: Optional[MessageStatus] = None


# Properties shared by models stored in DB
class MessageInDBBase(MessageBase):
    """Base schema for message in database."""
    id: int
    candidate_id: int
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Properties to return to client
class Message(MessageInDBBase):
    """Schema for returning a message to the client."""
    pass


# Properties stored in DB
class MessageInDB(MessageInDBBase):
    """Schema for message in database."""
    pass
