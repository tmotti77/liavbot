"""Database initialization script."""

import asyncio
import argparse
from typing import Any

from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine
from app.models import Base


async def create_tables() -> None:
    """Create database tables."""
    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        
        # Create necessary extensions
        await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
    
    print("Database tables created successfully.")


async def drop_tables() -> None:
    """Drop all database tables (use with caution!)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    print("Database tables dropped successfully.")


async def reset_database() -> None:
    """Reset the database by dropping and recreating all tables."""
    print("Resetting database...")
    await drop_tables()
    await create_tables()


def main() -> None:
    """Handle command line arguments."""
    parser = argparse.ArgumentParser(description="Database management utility")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Create tables command
    subparsers.add_parser("create", help="Create database tables")
    
    # Drop tables command
    subparsers.add_parser("drop", help="Drop all database tables")
    
    # Reset database command
    subparsers.add_parser("reset", help="Reset database (drop and recreate all tables)")
    
    args = parser.parse_args()
    
    if args.command == "create":
        asyncio.run(create_tables())
    elif args.command == "drop":
        confirm = input(
            "Are you sure you want to drop all tables? This cannot be undone! (y/n): "
        )
        if confirm.lower() == 'y':
            asyncio.run(drop_tables())
    elif args.command == "reset":
        confirm = input(
            "Are you sure you want to reset the database? This will drop all tables! (y/n): "
        )
        if confirm.lower() == 'y':
            asyncio.run(reset_database())


if __name__ == "__main__":
    main()
