"""Verse lookup, random, topic, and search handlers infused with Orthodox Christian tradition."""

import logging
from pathlib import Path
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
from telegram.ext import ContextTypes
from database import db
from bible_service import bible_service, BibleVerse
from scheduler import build_verse_keyboard
from handlers.common import safe_send_or_edit_text

logger = logging.getLogger(__name__)


def get_topics_keyboard() -> InlineKeyboardMarkup:
    """Generates an inline keyboard listing available spiritual themes."""
    topics = bible_service.get_available_topics()
    keyboard = []
    row = []
    for i, topic in enumerate(topics):
        row.append(InlineKeyboardButton(f"☦️ {topic}", callback_data=f"top:{topic}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append(
        [
            InlineKeyboardButton("🎲 Random Scripture", callback_data="btn_random"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ]
    )
    return InlineKeyboardMarkup(keyboard)


async def render_verse_response(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    verse: BibleVerse,
    title: str,
    keyboard: InlineKeyboardMarkup,
    user_id: int,
) -> None:
    """
    Renders a verse with aesthetic Orthodox Christian icon/wallpaper if enabled, or clean text.
    Handles smooth transitions between photo and text messages across Telegram clients.
    Uses local pre-downloaded icon wallpaper files for instant, 100% reliable image delivery.
    """
    user = db.get_user(user_id) if user_id else None
    images_enabled = bool(user.get("images_enabled", 1)) if user else True

    msg_html = bible_service.format_verse_html(
        verse, title=title, include_reflection=True
    )

    has_image = bool(images_enabled and (verse.image_path or verse.image_url))

    if update.callback_query:
        query = update.callback_query
        try:
            await query.answer()
        except Exception:
            pass

        # 1. Render as Photo message if wallpapers/icons are enabled
        if has_image:
            # If previous message is already a photo message, edit media in-place
            if query.message and query.message.photo:
                try:
                    if verse.image_path and Path(verse.image_path).exists():
                        with open(verse.image_path, "rb") as pf:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=pf,
                                    caption=msg_html,
                                    parse_mode="HTML",
                                ),
                                reply_markup=keyboard,
                            )
                            return
                    elif verse.image_url:
                        await query.edit_message_media(
                            media=InputMediaPhoto(
                                media=verse.image_url,
                                caption=msg_html,
                                parse_mode="HTML",
                            ),
                            reply_markup=keyboard,
                        )
                        return
                except Exception as e:
                    logger.debug(f"edit_message_media error: {e}. Falling back to delete and send_photo.")

            # If previous message was text or edit_message_media failed, delete and send photo
            if query.message:
                try:
                    await query.message.delete()
                except Exception:
                    pass
                try:
                    if verse.image_path and Path(verse.image_path).exists():
                        with open(verse.image_path, "rb") as pf:
                            await query.message.chat.send_photo(
                                photo=pf,
                                caption=msg_html,
                                parse_mode="HTML",
                                reply_markup=keyboard,
                            )
                            return
                    elif verse.image_url:
                        await query.message.chat.send_photo(
                            photo=verse.image_url,
                            caption=msg_html,
                            parse_mode="HTML",
                            reply_markup=keyboard,
                        )
                        return
                except Exception as e:
                    logger.warning(f"send_photo callback failed: {e}. Falling back to text.")

        # 2. Text mode (if images disabled or photo send failed)
        if query.message and query.message.photo:
            try:
                await query.message.delete()
            except Exception:
                pass
            try:
                await query.message.chat.send_message(
                    text=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )
                return
            except Exception as e:
                logger.error(f"Failed send_message after deleting photo: {e}")
                return

        if query.message:
            try:
                await query.edit_message_text(
                    text=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )
            except Exception:
                await query.message.chat.send_message(
                    text=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )

    elif update.message:
        if has_image:
            try:
                if verse.image_path and Path(verse.image_path).exists():
                    with open(verse.image_path, "rb") as pf:
                        await update.message.reply_photo(
                            photo=pf,
                            caption=msg_html,
                            parse_mode="HTML",
                            reply_markup=keyboard,
                        )
                        return
                elif verse.image_url:
                    await update.message.reply_photo(
                        photo=verse.image_url,
                        caption=msg_html,
                        parse_mode="HTML",
                        reply_markup=keyboard,
                    )
                    return
            except Exception as e:
                logger.warning(f"Failed to reply_photo: {e}. Falling back to text.")

        await update.message.reply_text(
            text=msg_html,
            parse_mode="HTML",
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )


async def today_verse_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sends today's Verse of the Day with aesthetic Orthodox Christian icon."""
    if update.callback_query:
        try:
            await update.callback_query.answer()
        except Exception:
            pass

    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    verse = await bible_service.get_daily_verse(translation=translation)
    is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
    keyboard = build_verse_keyboard(verse.reference, is_bm)

    await render_verse_response(
        update=update,
        context=context,
        verse=verse,
        title="☀️ Today's Verse & Sacred Icon",
        keyboard=keyboard,
        user_id=user_id,
    )


async def verse_lookup_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Looks up any Bible verse or passage by reference with instant cached response."""
    if not update.message:
        return

    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    args = context.args
    if not args:
        await update.message.reply_text(
            "📖 <b>Please specify a holy scripture reference.</b>\n\n"
            "<i>Examples:</i>\n"
            "• <code>/verse John 3:16</code>\n"
            "• <code>/verse Psalm 23:1-4</code>\n"
            "• <code>/verse Romans 8:28</code>\n"
            "• <code>/verse 1 Corinthians 13:4-7</code>",
            parse_mode="HTML",
        )
        return

    reference = " ".join(args).strip()

    verse = await bible_service.get_verse_by_reference(
        reference, translation=translation
    )

    if not verse:
        await update.message.reply_text(
            f"❌ <b>Could not find scripture for:</b> <code>{reference}</code>\n\n"
            "Please check your spelling (e.g. <code>John 3:16</code> or <code>Genesis 1:1</code>) and try again.",
            parse_mode="HTML",
        )
        return

    is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
    keyboard = build_verse_keyboard(verse.reference, is_bm)

    await render_verse_response(
        update=update,
        context=context,
        verse=verse,
        title="🔍 Holy Scripture Lookup",
        keyboard=keyboard,
        user_id=user_id,
    )


async def random_verse_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sends a random scripture verse with aesthetic Orthodox Christian icon."""
    if update.callback_query:
        try:
            await update.callback_query.answer()
        except Exception:
            pass

    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    verse = await bible_service.get_random_verse(translation=translation)
    is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
    keyboard = build_verse_keyboard(verse.reference, is_bm)

    await render_verse_response(
        update=update,
        context=context,
        verse=verse,
        title="🎲 Random Holy Scripture",
        keyboard=keyboard,
        user_id=user_id,
    )


async def topic_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Shows spiritual theme keyboard or fetches a verse by theme."""
    if update.callback_query:
        try:
            await update.callback_query.answer()
        except Exception:
            pass

    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    args = context.args if context and context.args else None

    if args:
        topic_name = " ".join(args).strip()
        verse = await bible_service.get_random_verse(
            topic=topic_name, translation=translation
        )
        is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
        keyboard = build_verse_keyboard(verse.reference, is_bm)

        await render_verse_response(
            update=update,
            context=context,
            verse=verse,
            title=f"📚 Spiritual Theme: {topic_name.title()}",
            keyboard=keyboard,
            user_id=user_id,
        )
        return

    topics_prompt = (
        "📚 <b>Browse Holy Scripture by Spiritual Theme</b>\n\n"
        "Select a spiritual theme below to receive sacred scripture with Orthodox Christian iconography:"
    )

    await safe_send_or_edit_text(
        update=update,
        text=topics_prompt,
        reply_markup=get_topics_keyboard(),
    )


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Searches curated verses for a given keyword."""
    if not update.message:
        return

    if not context.args:
        await update.message.reply_text(
            "🔍 <b>Please provide a keyword to search in Holy Scripture.</b>\n\n"
            "<i>Example:</i> <code>/search peace</code> or <code>/search light</code>",
            parse_mode="HTML",
        )
        return

    query = " ".join(context.args).strip()
    results = bible_service.search_curated_verses(query)

    if not results:
        await update.message.reply_text(
            f"🔍 No scripture found matching '<b>{query}</b>' in the curated treasury.\n\n"
            f"Try looking up a specific passage with <code>/verse &lt;reference&gt;</code>!",
            parse_mode="HTML",
        )
        return

    response_lines = [f"🔍 <b>Found {len(results)} verse(s) for '{query}':</b>\n"]
    for i, v in enumerate(results[:5], start=1):
        clean_txt = v.clean_text()
        if len(clean_txt) > 120:
            clean_txt = clean_txt[:117] + "..."
        response_lines.append(
            f"{i}. <b>{v.reference}</b>\n<i>\"{clean_txt}\"</i>\n"
        )

    if len(results) > 5:
        response_lines.append(f"<i>...and {len(results) - 5} more results.</i>")

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 Random Scripture", callback_data="btn_random")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu")],
        ]
    )

    await update.message.reply_text(
        text="\n".join(response_lines),
        parse_mode="HTML",
        reply_markup=keyboard,
    )


async def topic_callback_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handles clicks on spiritual theme buttons with aesthetic Orthodox icons."""
    query = update.callback_query
    if not query or not query.data:
        return

    try:
        await query.answer()
    except Exception:
        pass

    topic_name = query.data.split("top:", 1)[1]
    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    verse = await bible_service.get_random_verse(
        topic=topic_name, translation=translation
    )
    is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
    keyboard = build_verse_keyboard(verse.reference, is_bm)

    await render_verse_response(
        update=update,
        context=context,
        verse=verse,
        title=f"📚 Spiritual Theme: {topic_name}",
        keyboard=keyboard,
        user_id=user_id,
    )
