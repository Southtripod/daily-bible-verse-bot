"""Unit and integration tests for the Bible reading section and reader features."""

import pytest
import datetime
from pathlib import Path

from bible_books import (
    BIBLE_BOOKS,
    find_book,
    get_book_by_id,
    get_adjacent_chapter,
    get_daily_reading_plan,
)
from bible_service import BibleService, BibleChapter
from database import Database
from handlers.reading import (
    build_reading_hub_keyboard,
    build_testament_keyboard,
    build_category_books_keyboard,
    build_chapters_keyboard,
    build_chapter_reader_keyboard,
    build_reading_plan_keyboard,
)


@pytest.fixture
def temp_db(tmp_path: Path):
    """Fixture providing an isolated SQLite database."""
    db_file = tmp_path / "test_reading.db"
    return Database(str(db_file))


@pytest.fixture
def service():
    """Returns BibleService instance."""
    return BibleService()


# ─────────────────────────────────────────────────────────────
# 1. BIBLE BOOKS & METADATA TESTS
# ─────────────────────────────────────────────────────────────

def test_bible_books_canonical_count():
    """Verify standard 66 books and 1189 total chapters."""
    assert len(BIBLE_BOOKS) == 66
    ot_books = [b for b in BIBLE_BOOKS if b.testament == "OT"]
    nt_books = [b for b in BIBLE_BOOKS if b.testament == "NT"]
    assert len(ot_books) == 39
    assert len(nt_books) == 27
    total_chapters = sum(b.chapters for b in BIBLE_BOOKS)
    assert total_chapters == 1189


def test_find_book_by_various_queries():
    """Verify find_book matches names, slugs, and abbreviations."""
    assert find_book("Genesis").id == "genesis"
    assert find_book("gen").id == "genesis"
    assert find_book("1cor").id == "1-corinthians"
    assert find_book("1 Corinthians").id == "1-corinthians"
    assert find_book("first corinthians").id == "1-corinthians"
    assert find_book("psalm").id == "psalms"
    assert find_book("psalms").id == "psalms"
    assert find_book("rev").id == "revelation"
    assert find_book("NonExistentBook123") is None


def test_adjacent_chapter_navigation():
    """Verify adjacent chapter calculation across intra-book and inter-book boundaries."""
    # First chapter of the Bible (Genesis 1)
    prev_info, next_info = get_adjacent_chapter("genesis", 1)
    assert prev_info is None
    assert next_info == ("genesis", 2)

    # Middle chapter of Genesis
    prev_info, next_info = get_adjacent_chapter("genesis", 5)
    assert prev_info == ("genesis", 4)
    assert next_info == ("genesis", 6)

    # Last chapter of Genesis (50) -> next should be Exodus 1
    prev_info, next_info = get_adjacent_chapter("genesis", 50)
    assert prev_info == ("genesis", 49)
    assert next_info == ("exodus", 1)

    # John 1 -> prev should be Luke 24, next should be John 2
    prev_info, next_info = get_adjacent_chapter("john", 1)
    assert prev_info == ("luke", 24)
    assert next_info == ("john", 2)

    # Last chapter of the Bible (Revelation 22)
    prev_info, next_info = get_adjacent_chapter("revelation", 22)
    assert prev_info == ("revelation", 21)
    assert next_info is None


def test_daily_reading_plan_generation():
    """Verify 3-portion daily reading plan returns OT, NT, and Wisdom portions."""
    day1 = get_daily_reading_plan(1)
    assert day1["day"] == 1
    assert "Genesis 1" in day1["ot"]
    assert "Matthew 1" in day1["nt"]
    assert "Psalms 1" in day1["wisdom"]

    day100 = get_daily_reading_plan(100)
    assert day100["day"] == 100
    assert day100["ot"] != ""
    assert day100["nt"] != ""
    assert day100["wisdom"] != ""


# ─────────────────────────────────────────────────────────────
# 2. CHAPTER FETCHING & PAGINATION TESTS
# ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_chapter_fetch(service):
    """Verify get_chapter returns BibleChapter with verses and translation."""
    ch = await service.get_chapter("john", 1, translation="web")
    assert ch is not None
    assert ch.book == "John"
    assert ch.chapter == 1
    assert len(ch.verses) > 0


def test_format_chapter_pages_pagination(service):
    """Verify chapter formatting splits long texts cleanly without errors."""
    mock_verses = [
        {"verse": i, "text": f"This is verse {i} with some inspirational words about love and faith."}
        for i in range(1, 40)
    ]
    mock_chapter = BibleChapter(
        book="Romans",
        book_id="romans",
        chapter=8,
        verses=mock_verses,
        translation="WEB",
    )

    pages = service.format_chapter_pages(mock_chapter, max_chars=800)
    assert len(pages) > 1
    assert "📖 <b>Romans 8</b>" in pages[0]
    assert "<b>1</b>" in pages[0]


# ─────────────────────────────────────────────────────────────
# 3. DATABASE PROGRESS & STREAK TESTS
# ─────────────────────────────────────────────────────────────

def test_database_reading_progress(temp_db):
    """Verify saving position and retrieving progress."""
    user_id = 998877

    # Initial state
    assert temp_db.get_reading_progress(user_id) is None

    # Record position
    temp_db.record_reading_position(
        user_id=user_id,
        book="John",
        book_id="john",
        chapter=3,
    )

    prog = temp_db.get_reading_progress(user_id)
    assert prog is not None
    assert prog["last_book"] == "John"
    assert prog["last_book_id"] == "john"
    assert prog["last_chapter"] == 3
    assert prog["chapters_read_count"] == 1

    # Record another chapter
    temp_db.record_reading_position(
        user_id=user_id,
        book="John",
        book_id="john",
        chapter=4,
    )
    prog2 = temp_db.get_reading_progress(user_id)
    assert prog2["last_chapter"] == 4
    assert prog2["chapters_read_count"] == 2


def test_database_daily_plan_streak(temp_db):
    """Verify streak tracking and idempotency."""
    user_id = 112233
    d1 = "2026-08-27"
    d2 = "2026-08-28"

    # Day 1 completion
    res1 = temp_db.complete_daily_reading_plan(user_id, d1)
    assert res1["already_completed"] is False
    assert res1["streak"] == 1

    # Repeat Day 1 completion (idempotent)
    res1_dup = temp_db.complete_daily_reading_plan(user_id, d1)
    assert res1_dup["already_completed"] is True
    assert res1_dup["streak"] == 1

    # Day 2 consecutive completion -> streak becomes 2
    res2 = temp_db.complete_daily_reading_plan(user_id, d2)
    assert res2["already_completed"] is False
    assert res2["streak"] == 2


# ─────────────────────────────────────────────────────────────
# 4. KEYBOARD BUILDERS TESTS
# ─────────────────────────────────────────────────────────────

def test_reading_keyboards_structure(temp_db):
    """Verify UI keyboards construct valid Telegram InlineKeyboardMarkup objects."""
    hub_kb = build_reading_hub_keyboard(user_id=123)
    assert len(hub_kb.inline_keyboard) >= 3

    ot_kb = build_testament_keyboard("ot")
    assert len(ot_kb.inline_keyboard) > 0

    cat_name, cat_kb = build_category_books_keyboard("ot", 0)
    assert "Law" in cat_name
    assert len(cat_kb.inline_keyboard) > 0

    book = get_book_by_id("psalms")
    ch_kb = build_chapters_keyboard(book, page=1)
    assert len(ch_kb.inline_keyboard) > 0

    reader_kb = build_chapter_reader_keyboard(
        book_id="john",
        chapter=1,
        current_page=1,
        total_pages=2,
        is_bookmarked=False,
    )
    assert len(reader_kb.inline_keyboard) >= 4

    plan = get_daily_reading_plan(1)
    plan_kb = build_reading_plan_keyboard(plan, 1)
    assert len(plan_kb.inline_keyboard) >= 4
