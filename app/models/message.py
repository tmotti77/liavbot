"""Message database model."""
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.candidate import Candidate  # noqa: F401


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


class Message(Base):
    """Message model representing communication with a candidate."""

    __tablename__ = "messages"

    # Message content
    content: Mapped[str] = Column(Text, nullable=False)
    direction: Mapped[MessageDirection] = Column(
        SQLEnum(MessageDirection), nullable=False, index=True
    )
    status: Mapped[MessageStatus] = Column(
        SQLEnum(MessageStatus), default=MessageStatus.PENDING, nullable=False, index=True
    )
    
    # Platform information
    platform: Mapped[str] = Column(String(50), nullable=False)  # e.g., "telegram", "linkedin"
    platform_message_id: Mapped[Optional[str]] = Column(String(255), nullable=True, index=True)
    
    # Metadata
    is_automated: Mapped[bool] = Column(Boolean, default=True, nullable=False)
    sent_at: Mapped[Optional[datetime]] = Column(DateTime, nullable=True)
    delivered_at: Mapped[Optional[datetime]] = Column(DateTime, nullable=True)
    read_at: Mapped[Optional[datetime]] = Column(DateTime, nullable=True)
    
    # Relationships
    candidate_id: Mapped[int] = Column(
        Integer, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="messages")
    
    def __repr__(self) -> str:
        """String representation of the message."""
        return f"<Message {self.direction} - {self.status}>"
    
    @property
    def is_inbound(self) -> bool:
        """Check if the message is inbound."""
        return self.direction == MessageDirection.INBOUND
    
    @property
    def is_outbound(self) -> bool:
        """Check if the message is outbound."""
        return self.direction == MessageDirection.OUTBOUND
