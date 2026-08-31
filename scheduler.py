"""Scheduler module for automated daily verse delivery."""

import asyncio
import datetime
import logging
from pathlib import Path
from typing import Optional
from telegram import Bot, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.error import Forbidden, BadRequest, TelegramError
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from database import db
from bible_service import bible_service

logger = logging.getLogger(__name__)


def build_verse_keyboard(reference: str, is_bookmarked: bool = False) -> InlineKeyboardMarkup:
    """Builds interactive action buttons for a verse."""
    bm_text = "❤️ In Treasury" if is_bookmarked else "⭐ Save to Treasury"
    bm_data = f"unbm:{reference}" if is_bookmarked else f"bm:{reference}"

    keyboard = [
        [
            InlineKeyboardButton(bm_text, callback_data=bm_data),
            InlineKeyboardButton("🎲 Another Scripture", callback_data="btn_random"),
        ],
        [
            InlineKeyboardButton("📚 Spiritual Themes", callback_data="btn_topics"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def send_daily_verse_to_user(
    bot: Bot, user_id: int, date_obj: Optional[datetime.date] = None
) -> bool:
    """Sends today's verse to a specific user."""
    user = db.get_user(user_id)
    translation = user.get("preferred_translation", "web") if user else "web"

    verse = await bible_service.get_daily_verse(
        date_obj=date_obj, translation=translation
    )
    is_bm = db.is_bookmarked(user_id, verse.reference)
    keyboard = build_verse_keyboard(verse.reference, is_bm)

    msg_html = bible_service.format_verse_html(
        verse, title="☀️ Your Daily Bible Verse", include_reflection=True
    )
    images_enabled = bool(user.get("images_enabled", 1)) if user else True
    has_image = bool(images_enabled and (verse.image_path or verse.image_url))

    try:
        if has_image:
            try:
                if verse.image_path and Path(verse.image_path).exists():
                    with open(verse.image_path, "rb") as pf:
                        await bot.send_photo(
                            chat_id=user_id,
                            photo=pf,
                            caption=msg_html,
                            parse_mode="HTML",
                            reply_markup=keyboard,
                        )
                elif verse.image_url:
                    await bot.send_photo(
                        chat_id=user_id,
                        photo=verse.image_url,
                        caption=msg_html,
                        parse_mode="HTML",
                        reply_markup=keyboard,
                    )
            except Forbidden:
                raise
            except Exception as photo_err:
                logger.warning(
                    f"Could not send photo to {user_id}: {photo_err}. Falling back to text message."
                )
                await bot.send_message(
                    chat_id=user_id,
                    text=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )
        else:
            await bot.send_message(
                chat_id=user_id,
                text=msg_html,
                parse_mode="HTML",
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        db.record_verse_history(user_id, verse.reference)
        return True
    except Forbidden:
        logger.warning(f"User {user_id} blocked the bot. Disabling subscription.")
        db.set_subscription(user_id, False)
        return False
    except BadRequest as e:
        logger.warning(f"BadRequest sending to {user_id}: {e}")
        return False
    except TelegramError as e:
        logger.error(f"Telegram error sending to {user_id}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error sending verse to {user_id}: {e}")
        return False


class VerseScheduler:
    """Manages scheduled daily broadcasting to subscribers."""

    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()

    async def _check_and_dispatch_verses(self) -> None:
        """Runs every minute: finds subscribers whose preferred local time has arrived."""
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        due_users = db.get_subscribers_due(now_utc)

        if not due_users:
            return

        logger.info(f"Dispatching daily verses to {len(due_users)} due subscribers...")

        for user in due_users:
            user_id = user["user_id"]
            local_date_str = user.get("local_date_str") or now_utc.strftime("%Y-%m-%d")

            success = await send_daily_verse_to_user(self.bot, user_id)
            if success:
                db.mark_user_sent(user_id, local_date_str)

            # Avoid hitting Telegram flood limits (30 msgs/sec maximum)
            await asyncio.sleep(0.05)

    def start(self) -> None:
        """Starts the background scheduler."""
        if not self.scheduler.running:
            self.scheduler.add_job(
                self._check_and_dispatch_verses,
                trigger=IntervalTrigger(seconds=60),
                id="daily_verse_dispatcher",
                replace_existing=True,
            )
            self.scheduler.start()
            logger.info("VerseScheduler started successfully.")

    def stop(self) -> None:
        """Stops the background scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("VerseScheduler stopped.")
