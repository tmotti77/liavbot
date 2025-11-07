from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import uuid

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user, get_current_active_superuser
from app.db.session import get_db
from app.models import User, Candidate, Message
from app.schemas import (
    User as UserSchema,
    UserCreate,
    UserUpdate,
    Candidate as CandidateSchema,
    Message as MessageSchema,
    MessageCreate,
    MessageUpdate,
)
from app.services.ai.message_generator import MessageGenerator, MessagePurpose, MessageTone
from app.services.queue.message_queue import send_message

router = APIRouter()
message_generator = MessageGenerator()

# Admin Dashboard Endpoints
@router.get("/dashboard/stats", response_model=Dict[str, Any])
async def get_dashboard_stats(
    current_user: User = Depends(get_current_active_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard statistics."""
    # Get total candidates
    result = await db.execute(select(func.count(Candidate.id)))
    total_candidates = result.scalar()
    
    # Get total messages
    result = await db.execute(select(func.count(Message.id)))
    total_messages = result.scalar()
    
    # Get messages by status
    result = await db.execute(
        select(Message.status, func.count(Message.id))
        .group_by(Message.status)
    )
    messages_by_status = dict(result.all())
    
    # Get recent activities
    result = await db.execute(
        select(Message)
        .order_by(Message.created_at.desc())
        .limit(10)
    )
    recent_activities = result.scalars().all()
    
    return {
        "total_candidates": total_candidates,
        "total_messages": total_messages,
        "messages_by_status": messages_by_status,
        "recent_activities": [
            {
                "id": str(activity.id),
                "content": activity.content[:50] + "..." if activity.content else "",
                "direction": activity.direction,
                "status": activity.status,
                "created_at": activity.created_at.isoformat(),
            }
            for activity in recent_activities
        ]
    }

# Candidate Management
@router.get("/candidates", response_model=List[CandidateSchema])
async def list_candidates(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List candidates with optional filtering and search."""
    query = select(Candidate)
    
    if search:
        search = f"%{search}%"
        query = query.where(
            or_(
                Candidate.first_name.ilike(search),
                Candidate.last_name.ilike(search),
                Candidate.email.ilike(search),
                Candidate.skills.any(search)
            )
        )
    
    if status:
        query = query.where(Candidate.status == status)
    
    result = await db.execute(query.offset(skip).limit(limit))
    return result.scalars().all()

@router.post("/candidates/{candidate_id}/message", response_model=MessageSchema)
async def send_message_to_candidate(
    candidate_id: str,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Send a message to a candidate."""
    # Get the candidate
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found"
        )
    
    # Create the message
    message = Message(
        candidate_id=candidate.id,
        content=message_data.content,
        direction="outbound",
        platform=message_data.platform,
        status="pending",
        is_automated=False,
        created_by=current_user.id
    )
    
    db.add(message)
    await db.commit()
    await db.refresh(message)
    
    # Send the message via the queue
    await send_message(
        candidate_id=candidate.id,
        content=message.content,
        platform=message.platform,
        metadata={
            "admin_user_id": str(current_user.id),
            "message_id": str(message.id)
        }
    )
    
    return message

@router.post("/candidates/{candidate_id}/generate-message")
async def generate_message_for_candidate(
    candidate_id: str,
    job_title: str,
    purpose: MessagePurpose = MessagePurpose.INITIAL_CONTACT,
    tone: MessageTone = MessageTone.PROFESSIONAL,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate a message for a candidate using AI."""
    # Get the candidate
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found"
        )
    
    # Generate the message
    message = await message_generator.generate_message(
        candidate=candidate,
        job_title=job_title,
        purpose=purpose,
        tone=tone,
        company_name="Your Company"  # TODO: Get from settings
    )
    
    return {"message": message}

# Message Templates
@router.get("/message-templates", response_model=Dict[str, Any])
async def get_message_templates():
    """Get available message templates and configurations."""
    return {
        "purposes": [purpose.value for purpose in MessagePurpose],
        "tones": [tone.value for tone in MessageTone],
        "default_templates": {
            "initial_contact": {
                "subject": "Opportunity at Our Company",
                "body": (
                    "Hello {candidate_name},\n\n"
                    "I came across your profile and was impressed by your background in {skills}. "
                    "We have an opening for a {job_title} position that I believe aligns well with your experience.\n\n"
                    "Would you be open to a quick chat to discuss this opportunity further?\n\n"
                    "Best regards,\n{your_name}"
                )
            },
            "follow_up": {
                "subject": "Following up on my previous message",
                "body": (
                    "Hi {candidate_name},\n\n"
                    "I wanted to follow up on my previous message about the {job_title} position. "
                    "I believe your skills in {skills} would be a great fit for our team.\n\n"
                    "Please let me know if you'd be interested in learning more.\n\n"
                    "Best regards,\n{your_name}"
                )
            }
        }
    }

# System Settings
@router.get("/settings")
async def get_system_settings(
    current_user: User = Depends(get_current_active_superuser)
):
    """Get system settings."""
    # TODO: Implement settings management
    return {
        "rate_limiting": {
            "messages_per_day": 100,
            "messages_per_hour": 20,
        },
        "notifications": {
            "email_notifications": True,
            "slack_notifications": False,
        },
        "ai": {
            "enabled": True,
            "model": "gpt-4",
        }
    }

@router.put("/settings")
async def update_system_settings(
    settings: Dict[str, Any],
    current_user: User = Depends(get_current_active_superuser)
):
    """Update system settings."""
    # TODO: Implement settings update logic
    return {"status": "success", "message": "Settings updated successfully"}

# User Management
@router.get("/users", response_model=List[UserSchema])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_superuser),
    db: AsyncSession = Depends(get_db)
):
    """List all users (admin only)."""
    result = await db.execute(select(User).offset(skip).limit(limit))
    return result.scalars().all()

@router.post("/users", response_model=UserSchema)
async def create_user(
    user: UserCreate,
    current_user: User = Depends(get_current_active_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Create a new user (admin only)."""
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create the user
    db_user = User(
        email=user.email,
        full_name=user.full_name,
        is_superuser=user.is_superuser,
        is_active=user.is_active,
    )
    db_user.set_password(user.password)
    
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    
    return db_user

@router.put("/users/{user_id}", response_model=UserSchema)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Update a user (admin only)."""
    # Get the user
    result = await db.execute(select(User).where(User.id == user_id))
    db_user = result.scalar_one_or_none()
    
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update user data
    if user_update.email is not None:
        db_user.email = user_update.email
    if user_update.full_name is not None:
        db_user.full_name = user_update.full_name
    if user_update.is_active is not None:
        db_user.is_active = user_update.is_active
    if user_update.is_superuser is not None:
        db_user.is_superuser = user_update.is_superuser
    if user_update.password is not None:
        db_user.set_password(user_update.password)
    
    await db.commit()
    await db.refresh(db_user)
    
    return db_user
