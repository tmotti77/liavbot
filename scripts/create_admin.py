#!/usr/bin/env python3
"""Script to create an admin user."""
import asyncio
import getpass
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.core.security import get_password_hash

async def create_admin_user():
    """Create an admin user."""
    print("\n=== Create Admin User ===\n")
    
    email = input("Email: ").strip()
    if not email:
        print("Email is required")
        return
        
    password = getpass.getpass("Password: ")
    if not password:
        print("Password is required")
        return
        
    confirm_password = getpass.getpass("Confirm password: ")
    if password != confirm_password:
        print("Passwords do not match")
        return
    
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        existing_user = await session.execute(
            User.select().where(User.email == email)
        )
        if existing_user.scalar_one_or_none():
            print(f"User with email {email} already exists")
            return
            
        # Create new admin user
        user = User(
            email=email,
            hashed_password=get_password_hash(password),
            is_superuser=True,
            is_active=True,
            full_name="Admin User"
        )
        
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        print(f"\n✅ Admin user {email} created successfully!")
        print("\nYou can now log in to the admin dashboard.")

if __name__ == "__main__":
    asyncio.run(create_admin_user())
