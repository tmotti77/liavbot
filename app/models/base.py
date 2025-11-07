"""Base database model."""
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Integer
from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import Mapped


@as_declarative()
class Base:
    """Base class for all database models."""

    id: Mapped[int] = Column(Integer, primary_key=True, index=True)
    created_at: Mapped[datetime] = Column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    @declared_attr
    def __tablename__(cls) -> str:
        ""
        Generate __tablename__ automatically.
        
        Converts CamelCase class name to snake_case table name.
        """
        return "".join([f"_{c.lower()}" if c.isupper() else c for c in cls.__name__]).lstrip(
            "_"
        )

    def to_dict(self) -> dict[str, Any]:
        ""
        Convert model instance to dictionary.
        
        Returns:
            Dictionary representation of the model instance
        """
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns  # type: ignore
        }
