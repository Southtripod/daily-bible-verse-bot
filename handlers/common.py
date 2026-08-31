"""Common utility functions for handlers."""

import logging
from typing import Optional
from telegram import Update, InlineKeyboardMarkup

logger = logging.getLogger(__name__)


async def safe_send_or_edit_text(
    update: Update,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True,
) -> None:
    """
    Safely edits an existing text message or sends a new text message if transitioning
    from a photo message or handling a direct command.
    """
    if update.callback_query:
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass

        if query.message:
            # If current message is a photo, edit_message_text fails in Telegram API.
            # Delete the photo message and send a clean text message.
            if query.message.photo:
                try:
                    await query.message.delete()
                except Exception:
                    pass
                try:
                    await query.message.chat.send_message(
                        text=text,
                        parse_mode=parse_mode,
                        reply_markup=reply_markup,
                        disable_web_page_preview=disable_web_page_preview,
                    )
                    return
                except Exception as e:
                    logger.warning(f"Failed send_message after deleting photo: {e}")
                    return

            # If current message is regular text, edit in-place
            try:
                await query.edit_message_text(
                    text=text,
                    parse_mode=parse_mode,
                    reply_markup=reply_markup,
                    disable_web_page_preview=disable_web_page_preview,
                )
                return
            except Exception as e:
                logger.debug(f"edit_message_text error: {e}. Falling back to send_message.")
                try:
                    await query.message.chat.send_message(
                        text=text,
                        parse_mode=parse_mode,
                        reply_markup=reply_markup,
                        disable_web_page_preview=disable_web_page_preview,
                    )
                except Exception as e2:
                    logger.error(f"Failed fallback send_message: {e2}")

    elif update.message:
        await update.message.reply_text(
            text=text,
            parse_mode=parse_mode,
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )
