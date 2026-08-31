"""Unit tests for scheduler and daily verse dispatching."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from telegram.error import Forbidden
from scheduler import send_daily_verse_to_user, build_verse_keyboard
from database import db


def test_build_verse_keyboard():
    """Verify inline keyboard structure."""
    kb_unbookmarked = build_verse_keyboard("John 3:16", is_bookmarked=False)
    assert kb_unbookmarked.inline_keyboard[0][0].text == "⭐ Save to Treasury"
    assert kb_unbookmarked.inline_keyboard[0][0].callback_data == "bm:John 3:16"

    kb_bookmarked = build_verse_keyboard("John 3:16", is_bookmarked=True)
    assert kb_bookmarked.inline_keyboard[0][0].text == "❤️ In Treasury"
    assert kb_bookmarked.inline_keyboard[0][0].callback_data == "unbm:John 3:16"


@pytest.mark.asyncio
async def test_send_daily_verse_success_photo_and_text():
    """Test successful dispatch with photo and text modes."""
    mock_bot = AsyncMock()
    mock_bot.send_photo.return_value = MagicMock()
    mock_bot.send_message.return_value = MagicMock()

    user_id = 777123
    db.register_or_update_user(user_id, "mockuser", "Mock")
    db.set_images_enabled(user_id, True)

    # 1. Image enabled mode -> send_photo called
    success = await send_daily_verse_to_user(mock_bot, user_id)
    assert success is True
    assert mock_bot.send_photo.called
    call_kwargs = mock_bot.send_photo.call_args.kwargs
    assert call_kwargs["chat_id"] == user_id
    assert "Daily Bible Verse" in call_kwargs["caption"]

    # 2. Text-only mode -> send_message called
    mock_bot.reset_mock()
    db.set_images_enabled(user_id, False)
    success2 = await send_daily_verse_to_user(mock_bot, user_id)
    assert success2 is True
    assert mock_bot.send_message.called


@pytest.mark.asyncio
async def test_send_daily_verse_forbidden_unsubscribes():
    """Test that if a user blocked the bot (Forbidden), their subscription is turned off."""
    mock_bot = AsyncMock()
    mock_bot.send_photo.side_effect = Forbidden("Bot was blocked by the user")
    mock_bot.send_message.side_effect = Forbidden("Bot was blocked by the user")

    user_id = 888456
    db.register_or_update_user(user_id, "blocked_user", "Blocked")
    db.set_subscription(user_id, True)

    success = await send_daily_verse_to_user(mock_bot, user_id)
    assert success is False
    user = db.get_user(user_id)
    assert user["is_subscribed"] == 0
