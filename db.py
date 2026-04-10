"""
db.py — async SQLite layer
Stores every message with username, guild/channel, content, and timestamp.
"""

import aiosqlite
import json
from datetime import datetime, timezone

DB_PATH = "messages.db"


async def init_db():
    """Create tables if they don't exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id  TEXT    NOT NULL UNIQUE,
                username    TEXT    NOT NULL,
                user_id     TEXT    NOT NULL,
                guild       TEXT,
                channel     TEXT    NOT NULL,
                content     TEXT    NOT NULL,
                timestamp   TEXT    NOT NULL,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_username  ON messages(username)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_timestamp ON messages(timestamp)"
        )
        await db.commit()
    print("[DB] Initialized messages.db")


async def save_message(msg) -> dict:
    """
    Persist a discord.Message object.
    Returns the row as a dict (useful for broadcasting over WebSocket).
    """
    row = {
        "message_id": str(msg.id),
        "username":   str(msg.author),          # e.g. "alice#0000"
        "user_id":    str(msg.author.id),
        "guild":      str(msg.guild) if msg.guild else "DM",
        "channel":    str(msg.channel),
        "content":    msg.content,
        "timestamp":  msg.created_at.replace(
                          tzinfo=timezone.utc
                      ).isoformat(),
    }

    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                """
                INSERT INTO messages
                    (message_id, username, user_id, guild, channel, content, timestamp)
                VALUES
                    (:message_id, :username, :user_id, :guild, :channel, :content, :timestamp)
                """,
                row,
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            pass  # duplicate (e.g. bot restart sees cached events)

    return row


async def fetch_recent(limit: int = 50) -> list[dict]:
    """Return the most recent `limit` messages, newest first."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM messages ORDER BY timestamp DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]
