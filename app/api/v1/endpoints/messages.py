"""API endpoints for managing messages."""

from datetime import datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models import Message as DBMessage
from app.schemas.message import Message, MessageCreate, MessageUpdate, MessageStatus

router = APIRouter()


@router.get("/", response_model=List[Message])
async def read_messages(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    candidate_id: Optional[int] = None,
    status: Optional[MessageStatus] = None,
    direction: Optional[str] = None,
    current_user: Any = Depends(get_current_active_user),
) -> Any:
    """
    Retrieve messages with optional filtering.
    
    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        candidate_id: Filter by candidate ID
        status: Filter by status
        direction: Filter by direction (inbound/outbound)
        current_user: Current authenticated user
        
    Returns:
        List of messages
    """
    query = select(DBMessage).offset(skip).limit(limit)
    
    if candidate_id is not None:
        query = query.where(DBMessage.candidate_id == candidate_id)
    if status is not None:
        query = query.where(DBMessage.status == status)
    if direction is not None:
        query = query.where(DBMessage.direction == direction)
    
    result = await db.execute(query)
    messages = result.scalars().all()
    return messages


@router.post("/", response_model=Message, status_code=201)
async def create_message(
    *,
    db: AsyncSession = Depends(get_db),
    message_in: MessageCreate,
    current_user: Any = Depends(get_current_active_user),
) -> Any:
    """
    Create a new message.
    
    Args:
        db: Database session
        message_in: Message data to create
        current_user: Current authenticated user
        
    Returns:
        The created message
    """
    # Check if candidate exists
    from app.models.candidate import Candidate
    result = await db.execute(
        select(Candidate).where(Candidate.id == message_in.candidate_id)
    )
    if not result.scalars().first():
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )
    
    # Create new message
    message = DBMessage(
        **message_in.model_dump(),
        sent_at=datetime.utcnow() if message_in.direction == "outbound" else None
    )
    
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


@router.get("/{message_id}", response_model=Message)
async def read_message(
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(get_current_active_user),
) -> Any:
    """
    Get a specific message by ID.
    
    Args:
        message_id: ID of the message to retrieve
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        The requested message
    """
    result = await db.execute(
        select(DBMessage).where(DBMessage.id == message_id)
    )
    message = result.scalars().first()
    
    if not message:
        raise HTTPException(
            status_code=404,
            detail="Message not found"
        )
        
    return message


@router.put("/{message_id}", response_model=Message)
async def update_message(
    message_id: int,
    *,
    db: AsyncSession = Depends(get_db),
    message_in: MessageUpdate,
    current_user: Any = Depends(get_current_active_user),
) -> Any:
    """
    Update a message.
    
    Args:
        message_id: ID of the message to update
        db: Database session
        message_in: Message data to update
        current_user: Current authenticated user
        
    Returns:
        The updated message
    """
    result = await db.execute(
        select(DBMessage).where(DBMessage.id == message_id)
    )
    message = result.scalars().first()
    
    if not message:
        raise HTTPException(
            status_code=404,
            detail="Message not found"
        )
    
    # Update timestamps based on status changes
    if message_in.status == MessageStatus.DELIVERED and message.status != MessageStatus.DELIVERED:
        message.delivered_at = datetime.utcnow()
    elif message_in.status == MessageStatus.READ and message.status != MessageStatus.READ:
        message.read_at = datetime.utcnow()
    
    # Update model with new data
    update_data = message_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(message, field, value)
    
    await db.commit()
    await db.refresh(message)
    return message


@router.delete("/{message_id}", response_model=dict)
async def delete_message(
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(get_current_active_user),
) -> Any:
    """
    Delete a message.
    
    Args:
        message_id: ID of the message to delete
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Confirmation message
    """
    result = await db.execute(
        select(DBMessage).where(DBMessage.id == message_id)
    )
    message = result.scalars().first()
    
    if not message:
        raise HTTPException(
            status_code=404,
            detail="Message not found"
        )
    
    await db.delete(message)
    await db.commit()
    
    return {"message": "Message deleted successfully"}
