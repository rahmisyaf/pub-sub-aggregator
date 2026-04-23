import sqlite3
import os
import logging

# Path database di dalam container
DB_PATH = os.getenv("DB_PATH", "/app/data/aggregator.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Membuat tabel dengan aturan Composite Unique Key untuk menjamin Idempotency
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processed_events (
            topic TEXT,
            event_id TEXT,
            timestamp TEXT,
            source TEXT,
            payload TEXT,
            UNIQUE(topic, event_id)
        )
    """)
    conn.commit()
    conn.close()

def save_event(topic: str, event_id: str, timestamp: str, source: str, payload: str) -> bool:
    """Mengembalikan True jika tersimpan, False jika duplikat terdeteksi."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO processed_events (topic, event_id, timestamp, source, payload)
            VALUES (?, ?, ?, ?, ?)
        """, (topic, event_id, timestamp, source, payload))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_events_by_topic(topic: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT event_id, timestamp, source, payload FROM processed_events WHERE topic = ?", (topic,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_total_topics() -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(DISTINCT topic) FROM processed_events")
    count = cursor.fetchone()[0]
    conn.close()
    return count