"""Unit tests for BibleService module."""

import datetime
import pytest
from bible_service import BibleService, BibleVerse, BibleChapter


@pytest.fixture
def service():
    """Returns a BibleService instance."""
    return BibleService()


@pytest.mark.asyncio
async def test_curated_data_loaded(service):
    """Verify curated dataset is loaded and not empty."""
    assert len(service.curated_verses) > 0
    topics = service.get_available_topics()
    assert "Faith" in topics
    assert "Love" in topics
    assert "Peace" in topics


@pytest.mark.asyncio
async def test_daily_verse_deterministic(service):
    """Verify daily verse returns the same verse for the same date."""
    date1 = datetime.date(2026, 8, 28)
    v1 = await service.get_daily_verse(date_obj=date1)
    v2 = await service.get_daily_verse(date_obj=date1)

    assert v1.reference == v2.reference
    assert v1.text == v2.text
    assert v1.reflection is not None


@pytest.mark.asyncio
async def test_random_verse_topic(service):
    """Verify random verse with topic returns relevant verse."""
    verse = await service.get_random_verse(topic="Love")
    assert verse is not None
    assert verse.topic == "Love"


@pytest.mark.asyncio
async def test_search_curated_verses(service):
    """Verify searching for keywords returns matching verses."""
    results = service.search_curated_verses("peace")
    assert len(results) > 0
    assert any("peace" in r.text.lower() or "peace" in (r.topic or "").lower() for r in results)


@pytest.mark.asyncio
async def test_format_verse_html(service):
    """Verify HTML formatting output contains scripture, reference, and reflection."""
    verse = BibleVerse(
        reference="Romans 8:28",
        text="All things work together for good.",
        translation="WEB",
        topic="Faith",
        reflection="God works everything for your good.",
    )
    html = service.format_verse_html(verse, title="☀️ Test Verse")
    assert "☦️ <b>☀️ Test Verse</b> ☦️" in html
    assert "All things work together for good." in html
    assert "Romans 8:28" in html
    assert "Spiritual Theme: Faith" in html
    assert "Orthodox Reflection & Contemplation:" in html


@pytest.mark.asyncio
async def test_offline_reference_fallback(service):
    """Verify looking up a known curated reference works even if offline."""
    verse = await service.get_verse_by_reference("John 3:16")
    assert verse is not None
    assert "John 3:16" in verse.reference
    assert "eternal life" in verse.text.lower()


@pytest.mark.asyncio
async def test_verse_caching(service):
    """Verify in-memory caching returns cached verse."""
    verse1 = await service.get_verse_by_reference("Psalm 23:1-3", translation="web")
    assert verse1 is not None
    # Check cache entry exists
    assert ("psalm23:1-3", "web") in service._verse_cache
    verse2 = await service.get_verse_by_reference("Psalm 23:1-3", translation="web")
    assert verse1 is verse2


@pytest.mark.asyncio
async def test_chapter_caching(service):
    """Verify in-memory caching returns cached chapter."""
    ch1 = await service.get_chapter("john", 1, translation="web")
    assert ch1 is not None
    assert ("john", 1, "web") in service._chapter_cache
    ch2 = await service.get_chapter("john", 1, translation="web")
    assert ch1 is ch2


@pytest.mark.asyncio
async def test_cache_warming_and_close(service):
    """Verify warm_cache pre-loads today's verse and close cleans up session."""
    await service.warm_cache()
    today_key = (datetime.date.today().isoformat(), "web")
    assert today_key in service._daily_cache
    await service.close()
