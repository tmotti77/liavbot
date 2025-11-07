import asyncio
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from telethon import TelegramClient, events
from telethon.tl.types import User, Message as TgMessage, PeerChannel, PeerChat

from app.core.config import settings
from app.models.candidate import Candidate
from app.models.message import Message, MessageDirection, MessageStatus
from .base import BaseScraper

logger = logging.getLogger(__name__)

class TelegramScraper(BaseScraper):
    """Scraper for Telegram platform."""
    
    def __init__(self):
        super().__init__(platform="telegram")
        self.client: Optional[TelegramClient] = None
        self._message_handlers = []
        self._is_connected = False
        
    async def connect(self) -> bool:
        """Connect to Telegram using Telethon."""
        if self._is_connected and self.client and self.client.is_connected():
            return True
            
        try:
            self.client = TelegramClient(
                'recruitment_assistant_session',
                int(settings.TELEGRAM_API_ID),
                settings.TELEGRAM_API_HASH
            )
            
            # Start the client
            await self.client.start(phone=settings.TELEGRAM_PHONE)
            
            # Register message handler
            self.client.add_event_handler(
                self._handle_incoming_message,
                events.NewMessage(incoming=True)
            )
            
            self._is_connected = True
            logger.info("Successfully connected to Telegram")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Telegram: {e}")
            self._is_connected = False
            return False
    
    async def disconnect(self) -> None:
        """Disconnect from Telegram."""
        if self.client and self.client.is_connected():
            await self.client.disconnect()
            self._is_connected = False
            logger.info("Disconnected from Telegram")
    
    async def scrape_candidates(
        self,
        search_terms: List[str],
        limit: int = 50
    ) -> List[Candidate]:
        """
        Search for potential candidates in Telegram groups and channels.
        
        Args:
            search_terms: List of search terms to find relevant candidates
            limit: Maximum number of candidates to return per search term
            
        Returns:
            List of Candidate objects
        """
        if not await self.connect():
            raise RuntimeError("Failed to connect to Telegram")
            
        candidates = []
        
        for term in search_terms:
            try:
                logger.info(f"Searching for term: {term}")
                
                # Search for users, groups, and channels
                async for user in self.client.iter_participants(term, limit=limit):
                    if user.bot or user.is_self or getattr(user, 'deleted', False):
                        continue
                        
                    # Skip if we already have this candidate
                    if any(c.platform_id == str(user.id) for c in candidates):
                        continue
                        
                    candidate = Candidate(
                        first_name=getattr(user, 'first_name', ''),
                        last_name=getattr(user, 'last_name', ''),
                        username=user.username,
                        platform="telegram",
                        platform_id=str(user.id),
                        profile_url=f"https://t.me/{user.username}" if user.username else None,
                        status="new"
                    )
                    candidates.append(candidate)
                    
                    if len(candidates) >= limit:
                        break
                        
            except Exception as e:
                logger.error(f"Error searching for term '{term}': {e}")
                continue
                
        self.last_scraped_at = datetime.utcnow()
        logger.info(f"Found {len(candidates)} candidates")
        return candidates
    
    async def send_message(self, candidate: Candidate, message: str) -> Message:
        """
        Send a message to a candidate on Telegram.
        
        Args:
            candidate: The candidate to message
            message: The message content
            
        Returns:
            Message object representing the sent message
        """
        if not await self.connect():
            raise RuntimeError("Failed to connect to Telegram")
            
        try:
            # Try to get the user by ID or username
            if candidate.platform_id:
                user = await self.client.get_entity(int(candidate.platform_id))
            elif candidate.username:
                user = await self.client.get_entity(candidate.username)
            else:
                raise ValueError("Candidate must have either platform_id or username")
                
            # Send the message
            sent_message = await self.client.send_message(user.id, message)
            
            # Create and return the message object
            return self._create_message(
                content=message,
                direction=MessageDirection.OUTBOUND,
                candidate_id=candidate.id if hasattr(candidate, 'id') else None,
                platform_message_id=str(sent_message.id),
                status=MessageStatus.SENT
            )
            
        except Exception as e:
            logger.error(f"Failed to send message to {candidate}: {e}")
            return self._create_message(
                content=message,
                direction=MessageDirection.OUTBOUND,
                candidate_id=candidate.id if hasattr(candidate, 'id') else None,
                status=MessageStatus.FAILED
            )
    
    async def check_messages(self) -> List[Message]:
        """
        Check for new messages from candidates.
        
        Returns:
            List of new Message objects
        """
        messages = self._message_handlers.copy()
        self._message_handlers.clear()
        return messages
    
    async def _handle_incoming_message(self, event: events.NewMessage.Event) -> None:
        """Handle incoming messages from Telegram."""
        try:
            message = event.message
            sender = await message.get_sender()
            
            # Skip if not a user message
            if not isinstance(sender, User) or sender.bot or sender.is_self:
                return
                
            # Get or create candidate
            candidate = await self._get_or_create_candidate(sender)
            
            # Create message object
            msg = self._create_message(
                content=message.text,
                direction=MessageDirection.INBOUND,
                candidate_id=candidate.id if hasattr(candidate, 'id') else None,
                platform_message_id=str(message.id),
                status=MessageStatus.DELIVERED
            )
            
            # Add to message queue for processing
            self._message_handlers.append(msg)
            
        except Exception as e:
            logger.error(f"Error handling incoming message: {e}")
    
    async def _get_or_create_candidate(self, user: User) -> Candidate:
        """Get or create a candidate from a Telegram user."""
        return Candidate(
            first_name=getattr(user, 'first_name', ''),
            last_name=getattr(user, 'last_name', ''),
            username=user.username,
            platform="telegram",
            platform_id=str(user.id),
            profile_url=f"https://t.me/{user.username}" if user.username else None,
            status="new"
        )
