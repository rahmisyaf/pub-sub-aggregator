import httpx
import uuid
import time
import random
import asyncio
from datetime import datetime, timezone

AGGREGATOR_URL = "http://aggregator:8080/publish"
STATS_URL = "http://aggregator:8080/stats"
TOTAL_EVENTS = 5000
DUPLICATE_RATE = 0.20

async def wait_for_aggregator(client):
    """Fungsi pintar untuk menunggu Aggregator benar-benar siap."""
    print("Menunggu Aggregator siap menerima koneksi...")
    while True:
        try:
            # Coba ketuk pintu /stats
            response = await client.get(STATS_URL)
            if response.status_code == 200:
                print("Aggregator sudah SIAP! Mulai simulasi...")
                break
        except httpx.ConnectError:
            print("Aggregator belum siap, mencoba lagi dalam 2 detik...")
            await asyncio.sleep(2)

async def simulate_traffic():
    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. Tunggu sampai Aggregator siap!
        await wait_for_aggregator(client)
        
        print(f"Memulai simulasi: {TOTAL_EVENTS} events ({DUPLICATE_RATE*100}% duplikat).")
        events_to_send = []
        unique_count = int(TOTAL_EVENTS * (1 - DUPLICATE_RATE))
        duplicate_count = TOTAL_EVENTS - unique_count
        
        base_events = []
        for i in range(unique_count):
            event = {
                "topic": random.choice(["sys.logs", "app.metrics", "db.audit"]),
                "event_id": str(uuid.uuid4()),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": "publisher-sim",
                "payload": {"value": i}
            }
            base_events.append(event)
            events_to_send.append(event)
            
        for _ in range(duplicate_count):
            events_to_send.append(random.choice(base_events))
            
        random.shuffle(events_to_send)
        
        batch_size = 100
        for i in range(0, len(events_to_send), batch_size):
            batch = events_to_send[i:i+batch_size]
            await client.post(AGGREGATOR_URL, json=batch)
            print(f"Terkirim batch {i//batch_size + 1}")
            await asyncio.sleep(0.1) # Jeda antar batch
            
        print("Simulasi selesai. Silakan cek /stats di browser.")

if __name__ == "__main__":
    asyncio.run(simulate_traffic())