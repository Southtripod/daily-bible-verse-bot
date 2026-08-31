"""Unit tests for verse handlers and common rendering utilities."""

from unittest.mock import AsyncMock, MagicMock
import pytest
from telegram import Update, Message, CallbackQuery, Chat
from handlers.common import safe_send_or_edit_text
from handlers.verse import render_verse_response
from bible_service import BibleVerse
from scheduler import build_verse_keyboard


@pytest.mark.asyncio
async def test_safe_send_or_edit_text_message():
    """Verify safe_send_or_edit_text replies to a direct message."""
    update = MagicMock(spec=Update)
    update.callback_query = None
    mock_msg = MagicMock(spec=Message)
    mock_msg.reply_text = AsyncMock()
    update.message = mock_msg

    await safe_send_or_edit_text(update, text="Hello World")
    mock_msg.reply_text.assert_called_once()


@pytest.mark.asyncio
async def test_safe_send_or_edit_text_callback_text():
    """Verify safe_send_or_edit_text edits text when message is text."""
    update = MagicMock(spec=Update)
    update.message = None
    query = MagicMock(spec=CallbackQuery)
    query.answer = AsyncMock()
    query.edit_message_text = AsyncMock()
    msg = MagicMock(spec=Message)
    msg.photo = None
    query.message = msg
    update.callback_query = query

    await safe_send_or_edit_text(update, text="New text")
    query.answer.assert_called_once()
    query.edit_message_text.assert_called_once()


@pytest.mark.asyncio
async def test_safe_send_or_edit_text_callback_from_photo():
    """Verify safe_send_or_edit_text deletes photo message and sends clean text."""
    update = MagicMock(spec=Update)
    update.message = None
    query = MagicMock(spec=CallbackQuery)
    query.answer = AsyncMock()
    msg = MagicMock(spec=Message)
    msg.photo = [MagicMock()]  # Indicates message has a photo
    msg.delete = AsyncMock()
    chat = MagicMock(spec=Chat)
    chat.send_message = AsyncMock()
    query.message = msg
    query.message.chat = chat
    update.callback_query = query

    await safe_send_or_edit_text(update, text="Returned to Menu")
    query.answer.assert_called_once()
    msg.delete.assert_called_once()
    chat.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_render_verse_response_photo_message():
    """Verify render_verse_response sends reply_photo for message updates."""
    update = MagicMock(spec=Update)
    update.callback_query = None
    mock_msg = MagicMock(spec=Message)
    mock_msg.reply_photo = AsyncMock()
    update.message = mock_msg

    verse = BibleVerse(
        reference="John 3:16",
        text="For God so loved the world...",
        image_url="https://images.unsplash.com/test.jpg",
    )
    keyboard = build_verse_keyboard("John 3:16")

    await render_verse_response(
        update=update,
        context=MagicMock(),
        verse=verse,
        title="Test Verse",
        keyboard=keyboard,
        user_id=123,
    )

    mock_msg.reply_photo.assert_called_once()
