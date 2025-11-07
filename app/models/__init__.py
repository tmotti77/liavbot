"""Database models for the Recruitment Assistant application."""

from app.models.base import Base
from app.models.candidate import Candidate
from app.models.message import Message, MessageDirection, MessageStatus

# Import all models here to ensure they are registered with SQLAlchemy
__all__ = ["Base", "Candidate", "Message", "MessageDirection", "MessageStatus"]
