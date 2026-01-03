"""
Database Manager - SQLite async with aiosqlite
Handles all database operations for the bot.
"""
import aiosqlite
import os
from datetime import datetime
from typing import Optional, List, Dict, Any

from config import DATABASE_PATH


class DatabaseManager:
    """Async database manager for SQLite operations."""

    def __init__(self) -> None:
        self.db_path = DATABASE_PATH

    async def init(self) -> None:
        """Initialize database and create tables."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            # Guild configuration table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS guilds (
                    guild_id INTEGER PRIMARY KEY,
                    welcome_channel_id INTEGER,
                    welcome_message TEXT,
                    welcome_role_id INTEGER,
                    log_channel_id INTEGER,
                    ticket_category_id INTEGER,
                    ticket_support_role_id INTEGER,
                    ticket_counter INTEGER DEFAULT 0
                )
            """)

            # Tickets table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    channel_id INTEGER UNIQUE,
                    user_id INTEGER,
                    claimed_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    closed_at TIMESTAMP,
                    status TEXT DEFAULT 'open'
                )
            """)

            # Giveaways table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS giveaways (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    channel_id INTEGER,
                    message_id INTEGER UNIQUE,
                    host_id INTEGER,
                    prize TEXT,
                    winners_count INTEGER DEFAULT 1,
                    ends_at TIMESTAMP,
                    ended INTEGER DEFAULT 0
                )
            """)

            # Giveaway participants
            await db.execute("""
                CREATE TABLE IF NOT EXISTS giveaway_participants (
                    giveaway_id INTEGER,
                    user_id INTEGER,
                    PRIMARY KEY (giveaway_id, user_id),
                    FOREIGN KEY (giveaway_id) REFERENCES giveaways(id)
                )
            """)

            # Warnings table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS warnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    user_id INTEGER,
                    moderator_id INTEGER,
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            await db.commit()

    # =========================================================================
    # GUILD CONFIGURATION
    # =========================================================================
    async def get_guild(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get guild configuration."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM guilds WHERE guild_id = ?", (guild_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def ensure_guild(self, guild_id: int) -> Dict[str, Any]:
        """Ensure guild exists in database, create if not."""
        guild = await self.get_guild(guild_id)
        if not guild:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT INTO guilds (guild_id) VALUES (?)", (guild_id,)
                )
                await db.commit()
            guild = await self.get_guild(guild_id)
        return guild  # type: ignore

    async def update_guild(self, guild_id: int, **kwargs) -> None:
        """Update guild configuration."""
        await self.ensure_guild(guild_id)
        if not kwargs:
            return
        set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [guild_id]
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"UPDATE guilds SET {set_clause} WHERE guild_id = ?", values
            )
            await db.commit()

    # =========================================================================
    # TICKETS
    # =========================================================================
    async def create_ticket(
        self, guild_id: int, channel_id: int, user_id: int
    ) -> int:
        """Create a new ticket and return its ID."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """INSERT INTO tickets (guild_id, channel_id, user_id)
                   VALUES (?, ?, ?)""",
                (guild_id, channel_id, user_id),
            )
            await db.execute(
                """UPDATE guilds SET ticket_counter = ticket_counter + 1
                   WHERE guild_id = ?""",
                (guild_id,),
            )
            await db.commit()
            return cursor.lastrowid  # type: ignore

    async def get_ticket_by_channel(self, channel_id: int) -> Optional[Dict[str, Any]]:
        """Get ticket by channel ID."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM tickets WHERE channel_id = ?", (channel_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def close_ticket(self, channel_id: int) -> None:
        """Close a ticket."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """UPDATE tickets SET status = 'closed', closed_at = ?
                   WHERE channel_id = ?""",
                (datetime.utcnow(), channel_id),
            )
            await db.commit()

    async def claim_ticket(self, channel_id: int, moderator_id: int) -> None:
        """Claim a ticket."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE tickets SET claimed_by = ? WHERE channel_id = ?",
                (moderator_id, channel_id),
            )
            await db.commit()

    async def get_ticket_count(self, guild_id: int) -> int:
        """Get current ticket counter for guild."""
        guild = await self.ensure_guild(guild_id)
        return guild.get("ticket_counter", 0)

    # =========================================================================
    # GIVEAWAYS
    # =========================================================================
    async def create_giveaway(
        self,
        guild_id: int,
        channel_id: int,
        message_id: int,
        host_id: int,
        prize: str,
        winners_count: int,
        ends_at: datetime,
    ) -> int:
        """Create a new giveaway."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """INSERT INTO giveaways
                   (guild_id, channel_id, message_id, host_id, prize, winners_count, ends_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (guild_id, channel_id, message_id, host_id, prize, winners_count, ends_at),
            )
            await db.commit()
            return cursor.lastrowid  # type: ignore

    async def get_giveaway(self, message_id: int) -> Optional[Dict[str, Any]]:
        """Get giveaway by message ID."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM giveaways WHERE message_id = ?", (message_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def add_giveaway_participant(self, giveaway_id: int, user_id: int) -> bool:
        """Add participant to giveaway. Returns True if added, False if already exists."""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT INTO giveaway_participants (giveaway_id, user_id) VALUES (?, ?)",
                    (giveaway_id, user_id),
                )
                await db.commit()
                return True
        except aiosqlite.IntegrityError:
            return False

    async def remove_giveaway_participant(self, giveaway_id: int, user_id: int) -> None:
        """Remove participant from giveaway."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM giveaway_participants WHERE giveaway_id = ? AND user_id = ?",
                (giveaway_id, user_id),
            )
            await db.commit()

    async def get_giveaway_participants(self, giveaway_id: int) -> List[int]:
        """Get all participants for a giveaway."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT user_id FROM giveaway_participants WHERE giveaway_id = ?",
                (giveaway_id,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]

    async def get_active_giveaways(self) -> List[Dict[str, Any]]:
        """Get all active giveaways."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM giveaways WHERE ended = 0"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def end_giveaway(self, message_id: int) -> None:
        """Mark giveaway as ended."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE giveaways SET ended = 1 WHERE message_id = ?",
                (message_id,),
            )
            await db.commit()

    # =========================================================================
    # WARNINGS
    # =========================================================================
    async def add_warning(
        self, guild_id: int, user_id: int, moderator_id: int, reason: str
    ) -> int:
        """Add a warning to user."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """INSERT INTO warnings (guild_id, user_id, moderator_id, reason)
                   VALUES (?, ?, ?, ?)""",
                (guild_id, user_id, moderator_id, reason),
            )
            await db.commit()
            return cursor.lastrowid  # type: ignore

    async def get_warnings(self, guild_id: int, user_id: int) -> List[Dict[str, Any]]:
        """Get all warnings for a user in a guild."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT * FROM warnings WHERE guild_id = ? AND user_id = ?
                   ORDER BY created_at DESC""",
                (guild_id, user_id),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def clear_warnings(self, guild_id: int, user_id: int) -> int:
        """Clear all warnings for a user. Returns count of deleted warnings."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM warnings WHERE guild_id = ? AND user_id = ?",
                (guild_id, user_id),
            )
            await db.commit()
            return cursor.rowcount

    async def delete_warning(self, warning_id: int) -> bool:
        """Delete a specific warning. Returns True if deleted."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM warnings WHERE id = ?", (warning_id,)
            )
            await db.commit()
            return cursor.rowcount > 0
