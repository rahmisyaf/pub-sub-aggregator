import asyncio
import json
import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Any, Union
from src.database import init_db, save_event, get_events_by_topic, get_total_topics

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Global state untuk tracking performa & metrik
stats = {
    "received": 0,
    "unique_processed": 0,
    "duplicate_dropped": 0,
    "start_time": time.time()
}
queue = asyncio.Queue()

class EventModel(BaseModel):
    topic: str
    event_id: str
    timestamp: str
    source: str
    payload: Dict[str, Any]

async def idempotent_consumer():
    """Background task yang mengonsumsi antrean pesan secara asinkron."""
    while True:
        event: EventModel = await queue.get()
        
        # Proses deduplikasi ada di level database (SQLite Unique Constraint)
        saved = save_event(
            event.topic, event.event_id, event.timestamp, event.source, json.dumps(event.payload)
        )
        
        if saved:
            stats["unique_processed"] += 1
            logger.info(f"PROCESSED: {event.event_id} pada topic {event.topic}")
        else:
            stats["duplicate_dropped"] += 1
            logger.warning(f"DUPLICATE DROPPED: {event.event_id} pada topic {event.topic}")
            
        queue.task_done()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    consumer_task = asyncio.create_task(idempotent_consumer())
    yield
    consumer_task.cancel()

app = FastAPI(lifespan=lifespan)

@app.post("/publish")
async def publish_event(payload: Union[EventModel, List[EventModel]]):
    events = payload if isinstance(payload, list) else [payload]
    for event in events:
        stats["received"] += 1
        await queue.put(event)
    return {"status": "queued", "count": len(events)}

@app.get("/events")
async def get_events(topic: str):
    rows = get_events_by_topic(topic)
    return [{"event_id": r[0], "timestamp": r[1], "source": r[2], "payload": json.loads(r[3])} for r in rows]

@app.get("/stats")
async def get_stats():
    uptime = time.time() - stats["start_time"]
    return {
        "received": stats["received"],
        "unique_processed": stats["unique_processed"],
        "duplicate_dropped": stats["duplicate_dropped"],
        "topics": get_total_topics(),
        "uptime_seconds": round(uptime, 2)
    }