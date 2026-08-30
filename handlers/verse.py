"""Verse lookup, random, topic, and search handlers."""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database import db
from bible_service import bible_service, BibleVerse
from scheduler import build_verse_keyboard

logger = logging.getLogger(__name__)


def get_topics_keyboard() -> InlineKeyboardMarkup:
    """Generates an inline keyboard listing available topics."""
    topics = bible_service.get_available_topics()
    keyboard = []
    row = []
    for i, topic in enumerate(topics):
        row.append(InlineKeyboardButton(f"✨ {topic}", callback_data=f"top:{topic}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append(
        [
            InlineKeyboardButton("🎲 Random Verse", callback_data="btn_random"),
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
    """Renders a verse with aesthetic Christian wallpaper if enabled, or clean text."""
    user = db.get_user(user_id) if user_id else None
    images_enabled = bool(user.get("images_enabled", 1)) if user else True

    msg_html = bible_service.format_verse_html(
        verse, title=title, include_reflection=True
    )

    if update.message:
        if images_enabled and verse.image_url:
            try:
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
    elif update.callback_query:
        query = update.callback_query
        if query.message and query.message.photo:
            if images_enabled and verse.image_url:
                try:
                    from telegram import InputMediaPhoto
                    await query.edit_message_media(
                        media=InputMediaPhoto(media=verse.image_url, caption=msg_html, parse_mode="HTML"),
                        reply_markup=keyboard,
                    )
                    return
                except Exception as e:
                    logger.warning(f"Failed edit_message_media: {e}. Falling back to caption edit.")
            try:
                await query.edit_message_caption(
                    caption=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                )
                return
            except Exception as e:
                logger.warning(f"Failed edit_message_caption: {e}")

        try:
            await query.edit_message_text(
                text=msg_html,
                parse_mode="HTML",
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        except Exception:
            if query.message and query.message.chat:
                await query.message.chat.send_message(
                    text=msg_html,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True,
                )


async def today_verse_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sends today's Verse of the Day with aesthetic Christian wallpaper."""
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
        title="☀️ Today's Verse of the Day",
        keyboard=keyboard,
        user_id=user_id,
    )


async def verse_lookup_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Looks up any Bible verse or passage by reference."""
    if not update.message:
        return

    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    args = context.args
    if not args:
        await update.message.reply_text(
            "📖 <b>Please specify a scripture reference.</b>\n\n"
            "<i>Examples:</i>\n"
            "• <code>/verse John 3:16</code>\n"
            "• <code>/verse Psalm 23:1-4</code>\n"
            "• <code>/verse Romans 8:28</code>\n"
            "• <code>/verse 1 Corinthians 13:4-7</code>",
            parse_mode="HTML",
        )
        return

    reference = " ".join(args).strip()
    status_msg = await update.message.reply_text(
        f"🔍 <i>Searching for <b>{reference}</b>...</i>", parse_mode="HTML"
    )

    verse = await bible_service.get_verse_by_reference(
        reference, translation=translation
    )

    if not verse:
        await status_msg.edit_text(
            f"❌ <b>Could not find scripture for:</b> <code>{reference}</code>\n\n"
            "Please check your spelling (e.g. <code>John 3:16</code> or <code>Genesis 1:1</code>) and try again.",
            parse_mode="HTML",
        )
        return

    is_bm = db.is_bookmarked(user_id, verse.reference) if user_id else False
    keyboard = build_verse_keyboard(verse.reference, is_bm)
    msg_html = bible_service.format_verse_html(
        verse, title="📖 Scripture Lookup", include_reflection=True
    )

    await status_msg.edit_text(
        text=msg_html,
        parse_mode="HTML",
        reply_markup=keyboard,
        disable_web_page_preview=True,
    )


async def random_verse_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sends a random scripture verse with aesthetic Christian wallpaper."""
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
        title="🎲 Random Inspiration",
        keyboard=keyboard,
        user_id=user_id,
    )


async def topic_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Shows topic selection keyboard or fetches a verse by topic."""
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
            title=f"📚 Topic: {topic_name.title()}",
            keyboard=keyboard,
            user_id=user_id,
        )
        return

    topics_prompt = (
        "📚 <b>Browse Bible Verses by Topic</b>\n\n"
        "Select a theme below to receive inspiring scripture tailored to your need:"
    )

    if update.message:
        await update.message.reply_text(
            text=topics_prompt,
            parse_mode="HTML",
            reply_markup=get_topics_keyboard(),
        )
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=topics_prompt,
            parse_mode="HTML",
            reply_markup=get_topics_keyboard(),
        )


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Searches curated verses for a given keyword."""
    if not update.message:
        return

    if not context.args:
        await update.message.reply_text(
            "🔍 <b>Please provide a keyword to search.</b>\n\n"
            "<i>Example:</i> <code>/search peace</code> or <code>/search light</code>",
            parse_mode="HTML",
        )
        return

    query = " ".join(context.args).strip()
    results = bible_service.search_curated_verses(query)

    if not results:
        await update.message.reply_text(
            f"🔍 No verses found matching '<b>{query}</b>' in the curated database.\n\n"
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
            [InlineKeyboardButton("🎲 Random Verse", callback_data="btn_random")],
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
    """Handles clicks on topic buttons with aesthetic Christian wallpaper."""
    query = update.callback_query
    if not query or not query.data:
        return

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
        title=f"📚 Topic: {topic_name}",
        keyboard=keyboard,
        user_id=user_id,
    )
