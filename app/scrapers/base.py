from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.models.candidate import Candidate
from app.models.message import Message, MessageDirection, MessageStatus

class BaseScraper(ABC):
    """Base class for all scrapers."""
    
    def __init__(self, platform: str):
        self.platform = platform
        self.last_scraped_at: Optional[datetime] = None
    
    @abstractmethod
    async def connect(self) -> bool:
        """Connect to the platform's API or service."""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the platform's API or service."""
        pass
    
    @abstractmethod
    async def scrape_candidates(self, search_terms: List[str], limit: int = 50) -> List[Candidate]:
        """Scrape potential candidates based on search terms."""
        pass
    
    @abstractmethod
    async def send_message(self, candidate: Candidate, message: str) -> Message:
        """Send a message to a candidate."""
        pass
    
    @abstractmethod
    async def check_messages(self) -> List[Message]:
        """Check for new messages from candidates."""
        pass
    
    def _create_message(
        self,
        content: str,
        direction: MessageDirection,
        candidate_id: int,
        platform_message_id: Optional[str] = None,
        status: MessageStatus = MessageStatus.PENDING
    ) -> Message:
        """Helper method to create a message object."""
        return Message(
            content=content,
            direction=direction,
            platform=self.platform,
            platform_message_id=platform_message_id,
            candidate_id=candidate_id,
            status=status,
            is_automated=direction == MessageDirection.OUTBOUND
        )
