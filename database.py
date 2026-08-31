"""Database operations module for SQLite storage."""

import sqlite3
import datetime
from pathlib import Path
from typing import Optional, Any
from config import Config


class Database:
    """Manages SQLite database connections and queries."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or Config.DATABASE_PATH
        # Ensure parent folder exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        """Returns a connection with dictionary-like row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Creates tables and indexes if they don't already exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA journal_mode = WAL")
            cursor.execute("PRAGMA synchronous = NORMAL")

            # Users table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    is_subscribed INTEGER DEFAULT 1,
                    preferred_time TEXT DEFAULT '08:00',
                    timezone_offset REAL DEFAULT 0.0,
                    timezone_name TEXT DEFAULT 'UTC',
                    preferred_translation TEXT DEFAULT 'web',
                    images_enabled INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL,
                    last_sent_date TEXT DEFAULT ''
                )
                """
            )

            # Auto-migrate for existing databases if column missing
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN images_enabled INTEGER DEFAULT 1")
            except Exception:
                pass

            # Bookmarks table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS bookmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    reference TEXT NOT NULL,
                    verse_text TEXT NOT NULL,
                    translation TEXT DEFAULT 'web',
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, reference)
                )
                """
            )

            # Verse history
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS verse_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    reference TEXT NOT NULL,
                    sent_at TEXT NOT NULL
                )
                """
            )

            # Reading progress table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS reading_progress (
                    user_id INTEGER PRIMARY KEY,
                    last_book TEXT DEFAULT 'Genesis',
                    last_book_id TEXT DEFAULT 'genesis',
                    last_chapter INTEGER DEFAULT 1,
                    last_read_at TEXT NOT NULL,
                    chapters_read_count INTEGER DEFAULT 0,
                    plan_streak INTEGER DEFAULT 0,
                    last_plan_date TEXT DEFAULT ''
                )
                """
            )

            # Create helpful indexes
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_users_sub ON users(is_subscribed)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_bookmarks_user ON bookmarks(user_id)"
            )
            conn.commit()

    def register_or_update_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
    ) -> dict[str, Any]:
        """Registers a new user or updates their profile info."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO users (user_id, username, first_name, is_subscribed, preferred_time, timezone_offset, timezone_name, preferred_translation, created_at, last_sent_date)
                VALUES (?, ?, ?, 1, ?, 0.0, 'UTC', ?, ?, '')
                ON CONFLICT(user_id) DO UPDATE SET
                    username = COALESCE(excluded.username, users.username),
                    first_name = COALESCE(excluded.first_name, users.first_name)
                """,
                (
                    user_id,
                    username or "",
                    first_name or "",
                    Config.DEFAULT_DELIVERY_TIME,
                    Config.DEFAULT_TRANSLATION,
                    now,
                ),
            )
            conn.commit()
        return self.get_user(user_id)  # type: ignore

    def get_user(self, user_id: int) -> Optional[dict[str, Any]]:
        """Fetch user by Telegram user ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

    def set_subscription(self, user_id: int, is_subscribed: bool) -> bool:
        """Toggle daily verse subscription."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET is_subscribed = ? WHERE user_id = ?",
                (1 if is_subscribed else 0, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def set_delivery_time(self, user_id: int, preferred_time: str) -> bool:
        """Update preferred daily delivery time (format 'HH:MM')."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET preferred_time = ? WHERE user_id = ?",
                (preferred_time, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def set_timezone(
        self, user_id: int, tz_offset: float, tz_name: str = "UTC"
    ) -> bool:
        """Update user's timezone offset (in hours, e.g. +3.0, -5.0)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET timezone_offset = ?, timezone_name = ? WHERE user_id = ?",
                (tz_offset, tz_name, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def set_translation(self, user_id: int, translation: str) -> bool:
        """Update preferred Bible translation."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET preferred_translation = ? WHERE user_id = ?",
                (translation.lower(), user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def set_images_enabled(self, user_id: int, enabled: bool) -> bool:
        """Update user preference for receiving aesthetic verse images."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET images_enabled = ? WHERE user_id = ?",
                (1 if enabled else 0, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def mark_user_sent(self, user_id: int, date_str: str) -> None:
        """Marks that today's verse has been sent to user for the given date (YYYY-MM-DD)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET last_sent_date = ? WHERE user_id = ?",
                (date_str, user_id),
            )
            conn.commit()

    def get_subscribers_due(
        self, utc_now: Optional[datetime.datetime] = None
    ) -> list[dict[str, Any]]:
        """
        Returns a list of subscribed users who are scheduled to receive their daily verse
        at the current minute and haven't received one today in their local time.
        """
        if utc_now is None:
            utc_now = datetime.datetime.now(datetime.timezone.utc)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM users WHERE is_subscribed = 1"
            )
            subscribers = [dict(row) for row in cursor.fetchall()]

        due_users = []
        for user in subscribers:
            pref_time = user.get("preferred_time") or "08:00"
            try:
                target_hour, target_minute = map(int, pref_time.split(":"))
            except ValueError:
                target_hour, target_minute = 8, 0

            tz_offset = float(user.get("timezone_offset", 0.0))
            # Calculate user's current local time
            user_local_time = utc_now + datetime.timedelta(hours=tz_offset)
            user_local_date_str = user_local_time.strftime("%Y-%m-%d")

            # Check if current local hour & minute match target time (within current minute window)
            # and if today's verse hasn't been sent yet
            if (
                user_local_time.hour == target_hour
                and user_local_time.minute == target_minute
                and user.get("last_sent_date") != user_local_date_str
            ):
                due_users.append({**user, "local_date_str": user_local_date_str})

        return due_users

    def add_bookmark(
        self, user_id: int, reference: str, verse_text: str, translation: str = "web"
    ) -> bool:
        """Saves a verse to user's favorites/bookmarks."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO bookmarks (user_id, reference, verse_text, translation, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(user_id, reference) DO UPDATE SET
                        verse_text = excluded.verse_text,
                        translation = excluded.translation
                    """,
                    (user_id, reference, verse_text, translation, now),
                )
                conn.commit()
                return True
            except Exception:
                return False

    def remove_bookmark(self, user_id: int, reference: str) -> bool:
        """Removes a verse from user's bookmarks."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM bookmarks WHERE user_id = ? AND reference = ?",
                (user_id, reference),
            )
            conn.commit()
            return cursor.rowcount > 0

    def is_bookmarked(self, user_id: int, reference: str) -> bool:
        """Checks if a verse reference is saved by user."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM bookmarks WHERE user_id = ? AND reference = ?",
                (user_id, reference),
            )
            return cursor.fetchone() is not None

    def get_bookmarks(
        self, user_id: int, limit: int = 5, offset: int = 0
    ) -> list[dict[str, Any]]:
        """Retrieves paginated bookmarks for user."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, reference, verse_text, translation, created_at
                FROM bookmarks
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_bookmark_count(self, user_id: int) -> int:
        """Returns total number of saved verses for user."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM bookmarks WHERE user_id = ?", (user_id,)
            )
            row = cursor.fetchone()
            return row[0] if row else 0

    def record_verse_history(self, user_id: int, reference: str) -> None:
        """Logs a delivered verse in history."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO verse_history (user_id, reference, sent_at) VALUES (?, ?, ?)",
                (user_id, reference, now),
            )
            conn.commit()

    def get_stats(self) -> dict[str, int]:
        """Returns aggregate stats for administration."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM users WHERE is_subscribed = 1")
            active_subscribers = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM bookmarks")
            total_bookmarks = cursor.fetchone()[0]

            return {
                "total_users": total_users,
                "active_subscribers": active_subscribers,
                "total_bookmarks": total_bookmarks,
            }

    def record_reading_position(
        self, user_id: int, book: str, book_id: str, chapter: int
    ) -> None:
        """Saves user's current reading position and increments chapters read count."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO reading_progress (user_id, last_book, last_book_id, last_chapter, last_read_at, chapters_read_count, plan_streak, last_plan_date)
                VALUES (?, ?, ?, ?, ?, 1, 0, '')
                ON CONFLICT(user_id) DO UPDATE SET
                    last_book = excluded.last_book,
                    last_book_id = excluded.last_book_id,
                    last_chapter = excluded.last_chapter,
                    last_read_at = excluded.last_read_at,
                    chapters_read_count = reading_progress.chapters_read_count + 1
                """,
                (user_id, book, book_id.lower(), chapter, now),
            )
            conn.commit()

    def get_reading_progress(self, user_id: int) -> Optional[dict[str, Any]]:
        """Fetches reading position, chapters read count, and reading plan streak."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM reading_progress WHERE user_id = ?", (user_id,)
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

    def complete_daily_reading_plan(
        self, user_id: int, date_str: str
    ) -> dict[str, Any]:
        """
        Marks today's reading plan completed and updates reading streak.
        Returns dict with status ('already_completed', 'streak').
        """
        progress = self.get_reading_progress(user_id)
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()

        if progress and progress.get("last_plan_date") == date_str:
            return {
                "already_completed": True,
                "streak": progress.get("plan_streak", 1),
            }

        # Calculate streak continuation
        current_streak = progress.get("plan_streak", 0) if progress else 0
        last_date_str = progress.get("last_plan_date", "") if progress else ""

        new_streak = 1
        if last_date_str:
            try:
                last_dt = datetime.datetime.strptime(last_date_str, "%Y-%m-%d").date()
                curr_dt = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                if (curr_dt - last_dt).days == 1:
                    new_streak = current_streak + 1
                elif (curr_dt - last_dt).days == 0:
                    new_streak = current_streak
            except Exception:
                new_streak = 1

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO reading_progress (user_id, last_book, last_book_id, last_chapter, last_read_at, chapters_read_count, plan_streak, last_plan_date)
                VALUES (?, 'Genesis', 'genesis', 1, ?, 0, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    plan_streak = ?,
                    last_plan_date = ?,
                    last_read_at = ?
                """,
                (user_id, now, new_streak, date_str, new_streak, date_str, now),
            )
            conn.commit()

        return {"already_completed": False, "streak": new_streak}


# Singleton database instance
db = Database()
