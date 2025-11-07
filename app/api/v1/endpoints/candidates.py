"""API endpoints for managing candidates."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.candidate import Candidate as DBCandidate
from app.schemas.candidate import Candidate, CandidateCreate, CandidateUpdate

router = APIRouter()


@router.get("/", response_model=List[Candidate])
async def read_candidates(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    platform: Optional[str] = None,
    current_user: DBCandidate = Depends(get_current_active_user),
) -> Any:
    """
    Retrieve candidates with optional filtering.
    
    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        status: Filter by status
        platform: Filter by platform
        current_user: Current authenticated user
        
    Returns:
        List of candidates
    """
    query = select(DBCandidate).options(
        selectinload(DBCandidate.messages)
    ).offset(skip).limit(limit)
    
    if status:
        query = query.where(DBCandidate.status == status)
    if platform:
        query = query.where(DBCandidate.platform == platform)
        
    result = await db.execute(query)
    candidates = result.scalars().all()
    return candidates


@router.post("/", response_model=Candidate, status_code=201)
async def create_candidate(
    *,
    db: AsyncSession = Depends(get_db),
    candidate_in: CandidateCreate,
    current_user: DBCandidate = Depends(get_current_active_user),
) -> Any:
    """
    Create a new candidate.
    
    Args:
        db: Database session
        candidate_in: Candidate data to create
        current_user: Current authenticated user
        
    Returns:
        The created candidate
    """
    # Check if candidate with this email already exists
    result = await db.execute(
        select(DBCandidate).where(DBCandidate.email == candidate_in.email)
    )
    if result.scalars().first():
        raise HTTPException(
            status_code=400,
            detail="A candidate with this email already exists."
        )
    
    # Create new candidate
    candidate = DBCandidate(**candidate_in.model_dump())
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    return candidate


@router.get("/{candidate_id}", response_model=Candidate)
async def read_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: DBCandidate = Depends(get_current_active_user),
) -> Any:
    """
    Get a specific candidate by ID.
    
    Args:
        candidate_id: ID of the candidate to retrieve
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        The requested candidate
    """
    result = await db.execute(
        select(DBCandidate)
        .options(selectinload(DBCandidate.messages))
        .where(DBCandidate.id == candidate_id)
    )
    candidate = result.scalars().first()
    
    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )
        
    return candidate


@router.put("/{candidate_id}", response_model=Candidate)
async def update_candidate(
    candidate_id: int,
    *,
    db: AsyncSession = Depends(get_db),
    candidate_in: CandidateUpdate,
    current_user: DBCandidate = Depends(get_current_active_user),
) -> Any:
    """
    Update a candidate.
    
    Args:
        candidate_id: ID of the candidate to update
        db: Database session
        candidate_in: Candidate data to update
        current_user: Current authenticated user
        
    Returns:
        The updated candidate
    """
    result = await db.execute(
        select(DBCandidate).where(DBCandidate.id == candidate_id)
    )
    candidate = result.scalars().first()
    
    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )
    
    # Update model with new data
    update_data = candidate_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(candidate, field, value)
    
    await db.commit()
    await db.refresh(candidate)
    return candidate


@router.delete("/{candidate_id}", response_model=dict)
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: DBCandidate = Depends(get_current_active_user),
) -> Any:
    """
    Delete a candidate.
    
    Args:
        candidate_id: ID of the candidate to delete
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Confirmation message
    """
    result = await db.execute(
        select(DBCandidate).where(DBCandidate.id == candidate_id)
    )
    candidate = result.scalars().first()
    
    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )
    
    await db.delete(candidate)
    await db.commit()
    
    return {"message": "Candidate deleted successfully"}
