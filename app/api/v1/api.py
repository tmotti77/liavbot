"""API router for v1 endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints import candidates, messages, auth

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(
    auth.router, 
    prefix="/auth", 
    tags=["authentication"]
)
api_router.include_router(
    candidates.router, 
    prefix="/candidates", 
    tags=["candidates"]
)
api_router.include_router(
    messages.router, 
    prefix="/messages", 
    tags=["messages"]
)
