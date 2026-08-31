"""Bookmarks and favorites handlers."""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database import db
from bible_service import bible_service
from handlers.common import safe_send_or_edit_text

logger = logging.getLogger(__name__)

PER_PAGE = 3


async def bookmarks_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 1
) -> None:
    """Displays user's saved favorite Bible verses with seamless photo/text support."""
    user_id = update.effective_user.id if update.effective_user else 0
    if not user_id:
        return

    total_count = db.get_bookmark_count(user_id)
    if total_count == 0:
        msg_text = (
            "⭐ <b>Your Spiritual Treasury is currently empty!</b>\n\n"
            "Whenever you encounter holy scripture that inspires your prayer, tap the <b>'⭐ Save to Treasury'</b> button under it "
            "or type <code>/save &lt;reference&gt;</code> to keep it here for prayer and meditation."
        )
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("☀️ Today's Verse & Icon", callback_data="btn_today")],
                [InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu")],
            ]
        )
        await safe_send_or_edit_text(
            update=update,
            text=msg_text,
            reply_markup=keyboard,
        )
        return

    total_pages = (total_count + PER_PAGE - 1) // PER_PAGE
    page = max(1, min(page, total_pages))
    offset = (page - 1) * PER_PAGE
    items = db.get_bookmarks(user_id, limit=PER_PAGE, offset=offset)

    lines = [f"⭐ <b>Your Spiritual Treasury ({total_count} saved verses) — Page {page}/{total_pages}</b>\n"]
    for i, item in enumerate(items, start=offset + 1):
        ref = item.get("reference", "")
        text = " ".join(item.get("verse_text", "").split())
        trans = item.get("translation", "WEB")
        lines.append(f"{i}. 📍 <b>{ref}</b> <code>({trans})</code>\n<i>\"{text}\"</i>\n")

    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"bm_pg:{page-1}"))
    nav_row.append(InlineKeyboardButton(f"📄 {page}/{total_pages}", callback_data="noop"))
    if page < total_pages:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"bm_pg:{page+1}"))

    keyboard = [
        nav_row,
        [
            InlineKeyboardButton("🎲 Random Scripture", callback_data="btn_random"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ],
    ]

    await safe_send_or_edit_text(
        update=update,
        text="\n".join(lines),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def save_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Manually saves a verse reference to bookmarks."""
    if not update.message:
        return

    user_id = update.effective_user.id
    if not context.args:
        await update.message.reply_text(
            "⭐ <b>Please specify a verse to save.</b>\n\n"
            "<i>Example:</i> <code>/save John 3:16</code>",
            parse_mode="HTML",
        )
        return

    ref = " ".join(context.args).strip()
    verse = await bible_service.get_verse_by_reference(ref)
    if not verse:
        await update.message.reply_text(
            f"❌ Could not find verse for '<code>{ref}</code>'.",
            parse_mode="HTML",
        )
        return

    db.add_bookmark(
        user_id=user_id,
        reference=verse.reference,
        verse_text=verse.clean_text(),
        translation=verse.translation,
    )

    await update.message.reply_text(
        f"⭐ <b>Saved to Bookmarks!</b>\n\n📍 <b>{verse.reference}</b>\n<i>\"{verse.clean_text()}\"</i>",
        parse_mode="HTML",
    )


async def bookmark_toggle_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handles the 1-click Bookmark / Unbookmark inline button with instant response."""
    query = update.callback_query
    if not query or not query.data:
        return

    user_id = update.effective_user.id if update.effective_user else 0
    if not user_id:
        return

    data = query.data
    if data.startswith("bm:"):
        ref = data.split("bm:", 1)[1]
        try:
            await query.answer("⭐ Saved to Bookmarks!")
        except Exception:
            pass

        verse = await bible_service.get_verse_by_reference(ref)
        text = verse.clean_text() if verse else ""
        trans = verse.translation if verse else "WEB"
        db.add_bookmark(user_id, ref, text, trans)

        # Update button label to "❤️ Saved"
        if query.message and query.message.reply_markup:
            new_kb = []
            for row in query.message.reply_markup.inline_keyboard:
                new_row = []
                for btn in row:
                    if btn.callback_data == data:
                        new_row.append(
                            InlineKeyboardButton(
                                "❤️ Saved", callback_data=f"unbm:{ref}"
                            )
                        )
                    else:
                        new_row.append(btn)
                new_kb.append(new_row)
            try:
                await query.edit_message_reply_markup(
                    reply_markup=InlineKeyboardMarkup(new_kb)
                )
            except Exception:
                pass

    elif data.startswith("unbm:"):
        ref = data.split("unbm:", 1)[1]
        try:
            await query.answer("Removed from Bookmarks.")
        except Exception:
            pass

        db.remove_bookmark(user_id, ref)

        # Update button label to "⭐ Bookmark"
        if query.message and query.message.reply_markup:
            new_kb = []
            for row in query.message.reply_markup.inline_keyboard:
                new_row = []
                for btn in row:
                    if btn.callback_data == data:
                        new_row.append(
                            InlineKeyboardButton(
                                "⭐ Bookmark", callback_data=f"bm:{ref}"
                            )
                        )
                    else:
                        new_row.append(btn)
                new_kb.append(new_row)
            try:
                await query.edit_message_reply_markup(
                    reply_markup=InlineKeyboardMarkup(new_kb)
                )
            except Exception:
                pass

    elif data.startswith("bm_pg:"):
        page_num = int(data.split("bm_pg:")[1])
        await bookmarks_command(update, context, page=page_num)
