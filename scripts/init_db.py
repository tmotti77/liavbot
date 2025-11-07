#!/usr/bin/env python3
"""Initialize the database."""

import asyncio
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from app.db.init_db import create_tables, drop_tables, reset_database


async def init() -> None:
    """Initialize the database."""
    await create_tables()


if __name__ == "__main__":
    print("Initializing database...")
    asyncio.run(init())
