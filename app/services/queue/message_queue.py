import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any, Awaitable
from enum import Enum
import json

from dramatiq import actor, Message, Middleware, Worker
from dramatiq.brokers.redis import RedisBroker
from pydantic import BaseModel, Field

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.message import Message as MessageModel, MessageStatus, MessageDirection
from app.models.candidate import Candidate
from app.scrapers.factory import ScraperFactory

# Configure logging
logger = logging.getLogger(__name__)

# Initialize Redis broker
redis_broker = RedisBroker(
    url=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
)

# Add middleware for better error handling and retries
class CustomRetryMiddleware(Middleware):
    def after_process_message(self, broker, message, *, result=None, exception=None):
        if exception:
            logger.error(f"Task {message.message_id} failed: {exception}")
            retries = message.options.get('retries', 0)
            if retries < settings.MAX_RETRIES:
                eta = datetime.utcnow() + timedelta(minutes=2 ** retries)  # Exponential backoff
                broker.enqueue(message.copy(
                    queue_name=message.queue_name,
                    options={
                        **message.options,
                        'retries': retries + 1,
                        'eta': eta
                    }
                ))
                logger.info(f"Retrying task {message.message_id} (attempt {retries + 1})")

# Add middleware to broker
redis_broker.add_middleware(CustomRetryMiddleware())

# Message model for the queue
class QueueMessage(BaseModel):
    message_id: str
    candidate_id: int
    content: str
    direction: MessageDirection
    platform: str
    status: MessageStatus = MessageStatus.PENDING
    retry_count: int = 0
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    scheduled_for: Optional[datetime] = None

# Register actors
@actor(broker=redis_broker, queue_name="messages", max_retries=3)
def send_message_task(message_data: dict):
    """Background task to send a message to a candidate."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(_send_message_async(message_data))

@actor(broker=redis_broker, queue_name="messages", max_retries=3)
def process_incoming_message_task(message_data: dict):
    """Background task to process an incoming message from a candidate."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(_process_incoming_message_async(message_data))

@actor(broker=redis_broker, queue_name="scheduled", time_limit=60 * 60 * 1000)  # 1 hour limit
def process_scheduled_messages():
    """Background task to process scheduled messages."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(_process_scheduled_messages_async())

# Async implementations
async def _send_message_async(message_data: dict) -> dict:
    """Send a message to a candidate."""
    queue_message = QueueMessage(**message_data)
    
    async with AsyncSessionLocal() as db:
        try:
            # Get the candidate
            candidate = await db.get(Candidate, queue_message.candidate_id)
            if not candidate:
                raise ValueError(f"Candidate {queue_message.candidate_id} not found")
            
            # Get the appropriate scraper
            scraper = ScraperFactory.create_scraper(queue_message.platform)
            if not scraper:
                raise ValueError(f"No scraper available for platform: {queue_message.platform}")
            
            # Send the message
            message = await scraper.send_message(candidate, queue_message.content)
            
            # Save the sent message
            db_message = MessageModel(
                candidate_id=candidate.id,
                content=message.content,
                direction=MessageDirection.OUTBOUND,
                platform=queue_message.platform,
                status=message.status,
                is_automated=True,
                metadata={
                    "queue_message_id": queue_message.message_id,
                    **queue_message.metadata
                }
            )
            
            db.add(db_message)
            await db.commit()
            await db.refresh(db_message)
            
            return {
                "status": "success",
                "message_id": str(db_message.id),
                "status": message.status.value
            }
            
        except Exception as e:
            logger.error(f"Error sending message: {e}", exc_info=True)
            
            # Update message status to failed
            if 'db_message' in locals():
                db_message.status = MessageStatus.FAILED
                await db.commit()
            
            raise  # Re-raise to trigger retry

async def _process_incoming_message_async(message_data: dict) -> dict:
    """Process an incoming message from a candidate."""
    queue_message = QueueMessage(**message_data)
    
    async with AsyncSessionLocal() as db:
        try:
            # Get the candidate
            candidate = await db.get(Candidate, queue_message.candidate_id)
            if not candidate:
                raise ValueError(f"Candidate {queue_message.candidate_id} not found")
            
            # Save the incoming message
            db_message = MessageModel(
                candidate_id=candidate.id,
                content=queue_message.content,
                direction=MessageDirection.INBOUND,
                platform=queue_message.platform,
                status=MessageStatus.DELIVERED,
                is_automated=False,
                metadata={
                    "queue_message_id": queue_message.message_id,
                    **queue_message.metadata
                }
            )
            
            db.add(db_message)
            await db.commit()
            await db.refresh(db_message)
            
            # TODO: Trigger any automated response or notification
            
            return {
                "status": "success",
                "message_id": str(db_message.id)
            }
            
        except Exception as e:
            logger.error(f"Error processing incoming message: {e}", exc_info=True)
            raise  # Re-raise to trigger retry

async def _process_scheduled_messages_async() -> dict:
    """Process messages that are scheduled for sending."""
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.utcnow()
            
            # Get messages scheduled to be sent
            scheduled_messages = await db.execute(
                select(MessageModel)
                .where(
                    MessageModel.status == MessageStatus.SCHEDULED,
                    MessageModel.scheduled_for <= now
                )
                .order_by(MessageModel.scheduled_for)
                .limit(settings.BATCH_SIZE)
            )
            
            scheduled_messages = scheduled_messages.scalars().all()
            
            if not scheduled_messages:
                return {"status": "success", "processed": 0}
            
            # Process each message
            processed = 0
            for message in scheduled_messages:
                try:
                    # Update status to pending
                    message.status = MessageStatus.PENDING
                    await db.commit()
                    
                    # Send the message
                    await send_message(
                        candidate_id=message.candidate_id,
                        content=message.content,
                        platform=message.platform,
                        metadata={
                            "scheduled_message_id": str(message.id),
                            **(message.metadata or {})
                        }
                    )
                    
                    processed += 1
                    
                except Exception as e:
                    logger.error(f"Error processing scheduled message {message.id}: {e}")
                    message.status = MessageStatus.FAILED
                    await db.commit()
            
            return {"status": "success", "processed": processed}
            
        except Exception as e:
            logger.error(f"Error in process_scheduled_messages: {e}")
            raise

# Public API
async def send_message(
    candidate_id: int,
    content: str,
    platform: str,
    scheduled_for: Optional[datetime] = None,
    metadata: Optional[dict] = None
) -> str:
    """
    Send a message to a candidate.
    
    Args:
        candidate_id: ID of the candidate
        content: Message content
        platform: Platform to send the message on (e.g., 'telegram')
        scheduled_for: When to send the message (None for immediate)
        metadata: Additional metadata to store with the message
        
    Returns:
        Message ID
    """
    message_data = {
        "message_id": str(uuid.uuid4()),
        "candidate_id": candidate_id,
        "content": content,
        "direction": MessageDirection.OUTBOUND,
        "platform": platform,
        "status": MessageStatus.PENDING,
        "metadata": metadata or {},
    }
    
    if scheduled_for:
        # Schedule the message for later
        message_data["scheduled_for"] = scheduled_for.isoformat()
        
        # Save to database with scheduled status
        async with AsyncSessionLocal() as db:
            db_message = MessageModel(
                candidate_id=candidate_id,
                content=content,
                direction=MessageDirection.OUTBOUND,
                platform=platform,
                status=MessageStatus.SCHEDULED,
                scheduled_for=scheduled_for,
                is_automated=True,
                metadata={
                    "queue_message_id": message_data["message_id"],
                    **(metadata or {})
                }
            )
            
            db.add(db_message)
            await db.commit()
            
            # Schedule the task
            send_message_task.send_with_options(
                args=(message_data,),
                delay_until=scheduled_for
            )
    else:
        # Send immediately
        send_message_task.send(message_data)
    
    return message_data["message_id"]

async def process_incoming_message(
    candidate_id: int,
    content: str,
    platform: str,
    metadata: Optional[dict] = None
) -> str:
    """
    Process an incoming message from a candidate.
    
    Args:
        candidate_id: ID of the candidate
        content: Message content
        platform: Platform the message came from
        metadata: Additional metadata
        
    Returns:
        Message ID
    """
    message_data = {
        "message_id": str(uuid.uuid4()),
        "candidate_id": candidate_id,
        "content": content,
        "direction": MessageDirection.INBOUND,
        "platform": platform,
        "status": MessageStatus.DELIVERED,
        "metadata": metadata or {},
    }
    
    process_incoming_message_task.send(message_data)
    return message_data["message_id"]

async def start_message_worker():
    """Start the message processing worker."""
    # Start the worker in a separate thread
    import threading
    
    def run_worker():
        worker = Worker(redis_broker, worker_threads=4)
        worker.start()
    
    worker_thread = threading.Thread(target=run_worker, daemon=True)
    worker_thread.start()
    
    # Start the scheduled messages processor
    async def schedule_processor():
        while True:
            try:
                await process_scheduled_messages_async()
            except Exception as e:
                logger.error(f"Error in schedule_processor: {e}")
            await asyncio.sleep(60)  # Check every minute
    
    asyncio.create_task(schedule_processor())
    
    logger.info("Message worker started")
