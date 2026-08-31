"""Unit tests for ImageService and wallpaper integration."""

import pytest
import datetime
from pathlib import Path

from image_service import image_service, CHRISTIAN_THEME_IMAGES
from bible_service import BibleService
from database import Database


@pytest.fixture
def temp_db(tmp_path: Path):
    """Fixture providing an isolated SQLite database."""
    db_file = tmp_path / "test_images.db"
    return Database(str(db_file))


@pytest.fixture
def service():
    """Returns BibleService instance."""
    return BibleService()


def test_christian_theme_images_pool():
    """Verify image pools exist and have valid URLs."""
    assert len(CHRISTIAN_THEME_IMAGES) > 5
    assert "Love" in CHRISTIAN_THEME_IMAGES
    assert "Peace" in CHRISTIAN_THEME_IMAGES
    assert "General" in CHRISTIAN_THEME_IMAGES

    for theme, urls in CHRISTIAN_THEME_IMAGES.items():
        assert len(urls) > 0
        for u in urls:
            assert u.startswith("http://") or u.startswith("https://")


def test_get_verse_image_url_matching():
    """Verify topic matching and deterministic seed behavior."""
    # Topic matching
    love_url = image_service.get_verse_image_url(topic="Love")
    assert love_url in CHRISTIAN_THEME_IMAGES["Love"]

    peace_url = image_service.get_verse_image_url(topic="peace")
    assert peace_url in CHRISTIAN_THEME_IMAGES["Peace"]

    # Unknown topic falls back to General pool
    unknown_url = image_service.get_verse_image_url(topic="UnknownTheme123")
    assert unknown_url in CHRISTIAN_THEME_IMAGES["General"]

    # Deterministic seed returns same URL for same seed
    seed1_a = image_service.get_verse_image_url(topic="Hope", seed=42)
    seed1_b = image_service.get_verse_image_url(topic="Hope", seed=42)
    assert seed1_a == seed1_b


@pytest.mark.asyncio
async def test_bible_service_attaches_image(service):
    """Verify get_daily_verse and get_random_verse attach image_url and local image_path."""
    daily_v = await service.get_daily_verse(date_obj=datetime.date(2026, 8, 29))
    assert daily_v.image_url is not None
    assert daily_v.image_url.startswith("https://")
    assert daily_v.image_path is not None
    assert Path(daily_v.image_path).exists()

    random_v = await service.get_random_verse(topic="Strength")
    assert random_v.image_url is not None
    assert random_v.image_url.startswith("https://")
    assert random_v.image_path is not None
    assert Path(random_v.image_path).exists()


def test_get_verse_image_path():
    """Verify local wallpaper path is returned and valid."""
    path = image_service.get_verse_image_path(topic="Faith")
    assert path is not None
    assert Path(path).exists()
    assert Path(path).stat().st_size > 0


def test_database_images_enabled_preference(temp_db):
    """Verify users can enable and disable wallpaper images."""
    user_id = 445566
    temp_db.register_or_update_user(user_id=user_id, username="tester")
    user = temp_db.get_user(user_id)
    assert bool(user.get("images_enabled", 1)) is True

    # Disable images
    temp_db.set_images_enabled(user_id, False)
    user_updated = temp_db.get_user(user_id)
    assert bool(user_updated.get("images_enabled", 1)) is False

    # Re-enable images
    temp_db.set_images_enabled(user_id, True)
    user_re_enabled = temp_db.get_user(user_id)
    assert bool(user_re_enabled.get("images_enabled", 1)) is True
