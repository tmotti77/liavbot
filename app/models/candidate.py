"""Candidate database model."""
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.message import Message  # noqa: F401


class Candidate(Base):
    """Candidate model representing a potential job candidate."""

    __tablename__ = "candidates"

    # Personal Information
    first_name: Mapped[str] = Column(String(100), nullable=True)
    last_name: Mapped[str] = Column(String(100), nullable=True)
    email: Mapped[Optional[str]] = Column(String(255), unique=True, index=True, nullable=True)
    phone: Mapped[Optional[str]] = Column(String(50), nullable=True)
    
    # Professional Information
    current_position: Mapped[Optional[str]] = Column(String(255), nullable=True)
    current_company: Mapped[Optional[str]] = Column(String(255), nullable=True)
    location: Mapped[Optional[str]] = Column(String(255), nullable=True)
    
    # Platform Information
    platform: Mapped[str] = Column(String(50), nullable=False)  # e.g., "linkedin", "telegram"
    platform_id: Mapped[Optional[str]] = Column(String(255), nullable=True, index=True)
    profile_url: Mapped[Optional[str]] = Column(String(500), nullable=True)
    
    # Status
    status: Mapped[str] = Column(
        String(50),
        default="new",
        nullable=False,
        index=True,
        comment="Candidate status: new, contacted, responded, rejected, hired"
    )
    
    # Metadata
    is_active: Mapped[bool] = Column(Boolean, default=True, nullable=False)
    last_contacted: Mapped[Optional[datetime]] = Column(DateTime, nullable=True)
    
    # Relationships
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="candidate", cascade="all, delete-orphan"
    )
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("platform", "platform_id", name="_platform_uc"),
    )
    
    def __repr__(self) -> str:
        """String representation of the candidate."""
        return f"<Candidate {self.first_name} {self.last_name} ({self.platform})>"
    
    @property
    def full_name(self) -> str:
        """Get the full name of the candidate."""
        return f"{self.first_name or ''} {self.last_name or ''}".strip() or "Unknown"
