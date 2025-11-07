#!/usr/bin/env python3
"""Test script for the Telegram scraper."""

import asyncio
import logging
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from app.core.config import settings
from app.scrapers.telegram import TelegramScraper

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Test the Telegram scraper."""
    logger.info("Starting Telegram scraper test...")
    
    # Initialize the scraper
    scraper = TelegramScraper()
    
    try:
        # Connect to Telegram
        connected = await scraper.connect()
        if not connected:
            logger.error("Failed to connect to Telegram")
            return
        
        logger.info("Connected to Telegram successfully")
        
        # Search for candidates
        search_terms = ["python", "developer", "recruiter"]
        logger.info(f"Searching for candidates with terms: {', '.join(search_terms)}")
        
        candidates = await scraper.scrape_candidates(search_terms, limit=5)
        logger.info(f"Found {len(candidates)} candidates")
        
        # Print candidate information
        for i, candidate in enumerate(candidates, 1):
            logger.info(f"\nCandidate {i}:")
            logger.info(f"  Name: {candidate.first_name} {candidate.last_name}")
            logger.info(f"  Username: @{candidate.username}" if candidate.username else "  No username")
            logger.info(f"  Profile: {candidate.profile_url}" if candidate.profile_url else "  No profile URL")
            
            # Example: Send a test message (uncomment to enable)
            """
            if i <= 3:  # Only send to first 3 candidates
                message = (
                    "Hello! I'm an AI recruitment assistant. "
                    "I found your profile and thought you might be interested in a job opportunity. "
                    "Would you like to hear more?"
                )
                sent_message = await scraper.send_message(candidate, message)
                logger.info(f"  Message sent: {sent_message.status}")
                await asyncio.sleep(10)  # Rate limiting
            """
        
        # Wait for incoming messages
        logger.info("\nListening for incoming messages (press Ctrl+C to stop)...")
        while True:
            messages = await scraper.check_messages()
            for msg in messages:
                logger.info(f"\nNew message from candidate {msg.candidate_id}:")
                logger.info(f"  Content: {msg.content[:100]}...")
                logger.info(f"  Direction: {msg.direction}")
                logger.info(f"  Status: {msg.status}")
            
            await asyncio.sleep(5)  # Check for new messages every 5 seconds
            
    except asyncio.CancelledError:
        logger.info("\nStopping the scraper...")
    except Exception as e:
        logger.error(f"An error occurred: {e}", exc_info=True)
    finally:
        # Clean up
        await scraper.disconnect()
        logger.info("Disconnected from Telegram")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\nScript stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)
