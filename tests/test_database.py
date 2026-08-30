"""Unit tests for SQLite database operations."""

import os
import tempfile
import datetime
import pytest
from database import Database


@pytest.fixture
def test_db():
    """Create a temporary database for test runs."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
        db_path = tf.name

    db = Database(db_path=db_path)
    yield db

    # Cleanup after test
    try:
        os.remove(db_path)
    except OSError:
        pass


def test_user_registration(test_db):
    """Test user registration and lookup."""
    user = test_db.register_or_update_user(
        user_id=12345, username="testuser", first_name="Test"
    )
    assert user is not None
    assert user["user_id"] == 12345
    assert user["username"] == "testuser"
    assert user["first_name"] == "Test"
    assert user["is_subscribed"] == 1
    assert user["preferred_time"] == "08:00"
    assert user["timezone_offset"] == 0.0

    # Test update existing user
    updated = test_db.register_or_update_user(
        user_id=12345, username="updated_user", first_name="Updated"
    )
    assert updated["username"] == "updated_user"


def test_user_preferences(test_db):
    """Test updating user preferences (time, timezone, translation, subscription)."""
    test_db.register_or_update_user(12345, "testuser", "Test")

    # Subscription toggle
    assert test_db.set_subscription(12345, False) is True
    u = test_db.get_user(12345)
    assert u["is_subscribed"] == 0

    assert test_db.set_subscription(12345, True) is True
    u = test_db.get_user(12345)
    assert u["is_subscribed"] == 1

    # Delivery time
    assert test_db.set_delivery_time(12345, "07:15") is True
    u = test_db.get_user(12345)
    assert u["preferred_time"] == "07:15"

    # Timezone
    assert test_db.set_timezone(12345, 3.0, "UTC+3") is True
    u = test_db.get_user(12345)
    assert u["timezone_offset"] == 3.0
    assert u["timezone_name"] == "UTC+3"

    # Translation
    assert test_db.set_translation(12345, "kjv") is True
    u = test_db.get_user(12345)
    assert u["preferred_translation"] == "kjv"


def test_bookmarks(test_db):
    """Test adding, listing, checking, and deleting bookmarks."""
    user_id = 999
    test_db.register_or_update_user(user_id, "bookmark_user", "Bookie")

    assert test_db.is_bookmarked(user_id, "John 3:16") is False
    assert test_db.get_bookmark_count(user_id) == 0

    # Add bookmark
    added = test_db.add_bookmark(
        user_id, "John 3:16", "For God so loved the world...", "WEB"
    )
    assert added is True
    assert test_db.is_bookmarked(user_id, "John 3:16") is True
    assert test_db.get_bookmark_count(user_id) == 1

    # Add second bookmark
    test_db.add_bookmark(
        user_id, "Psalm 23:1", "Yahweh is my shepherd...", "WEB"
    )
    assert test_db.get_bookmark_count(user_id) == 2

    # Pagination
    bms = test_db.get_bookmarks(user_id, limit=1, offset=0)
    assert len(bms) == 1
    assert bms[0]["reference"] == "Psalm 23:1"

    # Remove bookmark
    removed = test_db.remove_bookmark(user_id, "John 3:16")
    assert removed is True
    assert test_db.is_bookmarked(user_id, "John 3:16") is False
    assert test_db.get_bookmark_count(user_id) == 1


def test_subscribers_due(test_db):
    """Test identifying subscribers due for dispatch based on timezone and time."""
    # User 1: preferred 08:00, UTC+0
    test_db.register_or_update_user(101, "u1", "User 1")
    test_db.set_delivery_time(101, "08:00")
    test_db.set_timezone(101, 0.0, "UTC")

    # User 2: preferred 11:00, UTC+3 -> local time 11:00 corresponds to UTC 08:00
    test_db.register_or_update_user(102, "u2", "User 2")
    test_db.set_delivery_time(102, "11:00")
    test_db.set_timezone(102, 3.0, "UTC+3")

    # User 3: preferred 09:00, UTC+0 -> not due at 08:00
    test_db.register_or_update_user(103, "u3", "User 3")
    test_db.set_delivery_time(103, "09:00")
    test_db.set_timezone(103, 0.0, "UTC")

    # Simulate UTC time: 2026-08-28 08:00:00
    utc_test_time = datetime.datetime(
        2026, 8, 28, 8, 0, 0, tzinfo=datetime.timezone.utc
    )

    due = test_db.get_subscribers_due(utc_test_time)
    due_ids = [u["user_id"] for u in due]

    assert 101 in due_ids  # 08:00 UTC == 08:00 Local
    assert 102 in due_ids  # 08:00 UTC + 3 hours == 11:00 Local
    assert 103 not in due_ids  # 08:00 UTC != 09:00 Local

    # Mark user 101 as sent
    test_db.mark_user_sent(101, "2026-08-28")
    due_after_sent = test_db.get_subscribers_due(utc_test_time)
    due_ids_after = [u["user_id"] for u in due_after_sent]
    assert 101 not in due_ids_after
    assert 102 in due_ids_after
