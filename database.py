"""
Database module for storing and retrieving chat messages.
"""
import aiosqlite
from datetime import datetime, timedelta
from typing import List, Dict, Any
import config


class Database:
    """Handles all database operations for storing chat messages."""

    def __init__(self, db_path: str = config.DATABASE_PATH):
        self.db_path = db_path

    async def initialize(self):
        """Initialize the database and create tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    text TEXT,
                    timestamp DATETIME NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_chat_timestamp
                ON messages(chat_id, timestamp)
            """)

            await db.commit()

    async def store_message(
        self,
        chat_id: int,
        message_id: int,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str,
        text: str,
        timestamp: datetime
    ):
        """Store a single message in the database."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO messages
                (chat_id, message_id, user_id, username, first_name, last_name, text, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (chat_id, message_id, user_id, username, first_name, last_name, text, timestamp))
            await db.commit()

    async def get_daily_messages(self, chat_id: int, date: datetime = None) -> List[Dict[str, Any]]:
        """
        Get all messages from a chat for a specific day.

        Args:
            chat_id: The chat ID to retrieve messages from
            date: The date to retrieve messages for (defaults to yesterday)

        Returns:
            List of message dictionaries
        """
        if date is None:
            # Default to yesterday
            date = datetime.now(config.TIMEZONE) - timedelta(days=1)

        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = date.replace(hour=23, minute=59, second=59, microsecond=999999)

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT
                    message_id,
                    user_id,
                    username,
                    first_name,
                    last_name,
                    text,
                    timestamp
                FROM messages
                WHERE chat_id = ?
                  AND timestamp >= ?
                  AND timestamp <= ?
                ORDER BY timestamp ASC
            """, (chat_id, start_of_day.isoformat(), end_of_day.isoformat())) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def delete_old_messages(self, days_to_keep: int = 7):
        """Delete messages older than specified days."""
        cutoff_date = datetime.now(config.TIMEZONE) - timedelta(days=days_to_keep)

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                DELETE FROM messages
                WHERE timestamp < ?
            """, (cutoff_date.isoformat(),))
            await db.commit()

    async def get_chat_ids(self) -> List[int]:
        """Get all unique chat IDs that have messages."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("""
                SELECT DISTINCT chat_id
                FROM messages
            """) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]
