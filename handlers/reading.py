"""Bible reading section and interactive reader handlers."""

import logging
import datetime
import random
from typing import Optional
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from database import db
from bible_books import (
    BIBLE_BOOKS,
    POPULAR_BOOKS,
    CATEGORIES_OT,
    CATEGORIES_NT,
    BookInfo,
    find_book,
    get_book_by_id,
    get_adjacent_chapter,
    get_daily_reading_plan,
)
from bible_service import bible_service, BibleChapter

logger = logging.getLogger(__name__)

CHAPTERS_PER_PAGE = 30
BOOKS_PER_PAGE = 8


# ─────────────────────────────────────────────────────────────
# KEYBOARD BUILDERS
# ─────────────────────────────────────────────────────────────

def build_reading_hub_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Builds the main Bible Reading Hub navigation keyboard."""
    progress = db.get_reading_progress(user_id) if user_id else None
    keyboard = []

    # Continue reading button if previous position exists
    if progress and progress.get("last_book") and progress.get("last_chapter"):
        last_book = progress.get("last_book")
        last_book_id = progress.get("last_book_id", "genesis")
        last_ch = progress.get("last_chapter", 1)
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"▶️ Continue: {last_book} {last_ch}",
                    callback_data=f"rd_ch:{last_book_id}:{last_ch}:1",
                )
            ]
        )

    keyboard.extend(
        [
            [
                InlineKeyboardButton("📜 Old Testament (39)", callback_data="rd_t:ot"),
                InlineKeyboardButton("✝️ New Testament (27)", callback_data="rd_t:nt"),
            ],
            [
                InlineKeyboardButton("🌟 Popular Books", callback_data="rd_t:pop"),
                InlineKeyboardButton("📅 Daily Reading Plan", callback_data="rd_pln"),
            ],
            [
                InlineKeyboardButton("🎲 Random Chapter", callback_data="rd_rnd"),
                InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
            ],
        ]
    )
    return InlineKeyboardMarkup(keyboard)


def build_testament_keyboard(testament_type: str) -> InlineKeyboardMarkup:
    """Builds category/book selection keyboard for OT, NT, or Popular books."""
    keyboard = []

    if testament_type == "ot":
        for idx, (cat_name, book_ids) in enumerate(CATEGORIES_OT):
            keyboard.append(
                [
                    InlineKeyboardButton(
                        f"📜 {cat_name} ({len(book_ids)})",
                        callback_data=f"rd_cat:ot:{idx}",
                    )
                ]
            )
    elif testament_type == "nt":
        for idx, (cat_name, book_ids) in enumerate(CATEGORIES_NT):
            keyboard.append(
                [
                    InlineKeyboardButton(
                        f"✝️ {cat_name} ({len(book_ids)})",
                        callback_data=f"rd_cat:nt:{idx}",
                    )
                ]
            )
    elif testament_type == "pop":
        row = []
        for b_id in POPULAR_BOOKS:
            book = get_book_by_id(b_id)
            if book:
                row.append(
                    InlineKeyboardButton(
                        f"📖 {book.name}", callback_data=f"rd_bk:{book.id}:1"
                    )
                )
                if len(row) == 2:
                    keyboard.append(row)
                    row = []
        if row:
            keyboard.append(row)

    keyboard.append(
        [
            InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ]
    )
    return InlineKeyboardMarkup(keyboard)


def build_category_books_keyboard(
    testament: str, cat_index: int
) -> tuple[str, InlineKeyboardMarkup]:
    """Lists books within a specific biblical category."""
    categories = CATEGORIES_OT if testament == "ot" else CATEGORIES_NT
    cat_index = max(0, min(cat_index, len(categories) - 1))
    cat_name, book_ids = categories[cat_index]

    keyboard = []
    row = []
    for b_id in book_ids:
        book = get_book_by_id(b_id)
        if book:
            row.append(
                InlineKeyboardButton(
                    f"{book.name}", callback_data=f"rd_bk:{book.id}:1"
                )
            )
            if len(row) == 2:
                keyboard.append(row)
                row = []
    if row:
        keyboard.append(row)

    keyboard.append(
        [
            InlineKeyboardButton("⬅️ Back to Categories", callback_data=f"rd_t:{testament}"),
            InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub"),
        ]
    )
    return cat_name, InlineKeyboardMarkup(keyboard)


def build_chapters_keyboard(book: BookInfo, page: int = 1) -> InlineKeyboardMarkup:
    """Builds a responsive numeric grid of chapters for a selected book."""
    total_chapters = book.chapters
    total_pages = (total_chapters + CHAPTERS_PER_PAGE - 1) // CHAPTERS_PER_PAGE
    page = max(1, min(page, total_pages))

    start_ch = (page - 1) * CHAPTERS_PER_PAGE + 1
    end_ch = min(page * CHAPTERS_PER_PAGE, total_chapters)

    keyboard = []
    row = []
    for ch in range(start_ch, end_ch + 1):
        row.append(
            InlineKeyboardButton(
                str(ch), callback_data=f"rd_ch:{book.id}:{ch}:1"
            )
        )
        if len(row) == 5:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    # Pagination controls if chapters > 30 (e.g. Psalms, Isaiah, Genesis)
    if total_pages > 1:
        nav_row = []
        if page > 1:
            nav_row.append(
                InlineKeyboardButton("◀️ Prev", callback_data=f"rd_bk:{book.id}:{page-1}")
            )
        nav_row.append(
            InlineKeyboardButton(f"📑 {page}/{total_pages}", callback_data="noop")
        )
        if page < total_pages:
            nav_row.append(
                InlineKeyboardButton("Next ▶️", callback_data=f"rd_bk:{book.id}:{page+1}")
            )
        keyboard.append(nav_row)

    t_type = "ot" if book.testament == "OT" else "nt"
    keyboard.append(
        [
            InlineKeyboardButton("📚 Choose Book", callback_data=f"rd_t:{t_type}"),
            InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub"),
        ]
    )
    return InlineKeyboardMarkup(keyboard)


def build_chapter_reader_keyboard(
    book_id: str,
    chapter: int,
    current_page: int,
    total_pages: int,
    is_bookmarked: bool = False,
) -> InlineKeyboardMarkup:
    """Builds navigation controls for the chapter reader view."""
    keyboard = []

    # Row 1: Page Navigation (if multi-page)
    if total_pages > 1:
        page_row = []
        if current_page > 1:
            page_row.append(
                InlineKeyboardButton(
                    "◀️ Prev Page",
                    callback_data=f"rd_ch:{book_id}:{chapter}:{current_page-1}",
                )
            )
        page_row.append(
            InlineKeyboardButton(
                f"📄 {current_page}/{total_pages}",
                callback_data="noop",
            )
        )
        if current_page < total_pages:
            page_row.append(
                InlineKeyboardButton(
                    "Next Page ▶️",
                    callback_data=f"rd_ch:{book_id}:{chapter}:{current_page+1}",
                )
            )
        keyboard.append(page_row)

    # Row 2: Adjacent Chapters Navigation (Across Books!)
    prev_info, next_info = get_adjacent_chapter(book_id, chapter)
    ch_nav_row = []
    if prev_info:
        prev_b_id, prev_ch = prev_info
        prev_book = get_book_by_id(prev_b_id)
        prev_label = f"⏮ {prev_book.name} {prev_ch}" if prev_book and prev_b_id != book_id else f"⏮ Ch {prev_ch}"
        ch_nav_row.append(
            InlineKeyboardButton(
                prev_label,
                callback_data=f"rd_ch:{prev_b_id}:{prev_ch}:1",
            )
        )
    else:
        ch_nav_row.append(InlineKeyboardButton("⏮ Start", callback_data="noop"))

    ch_nav_row.append(
        InlineKeyboardButton("📑 Chapters", callback_data=f"rd_bk:{book_id}:1")
    )

    if next_info:
        next_b_id, next_ch = next_info
        next_book = get_book_by_id(next_b_id)
        next_label = f"{next_book.name} {next_ch} ⏭" if next_book and next_b_id != book_id else f"Ch {next_ch} ⏭"
        ch_nav_row.append(
            InlineKeyboardButton(
                next_label,
                callback_data=f"rd_ch:{next_b_id}:{next_ch}:1",
            )
        )
    else:
        ch_nav_row.append(InlineKeyboardButton("End ⏭", callback_data="noop"))

    keyboard.append(ch_nav_row)

    # Row 3: Bookmark & Done
    bm_text = "❤️ Saved" if is_bookmarked else "⭐ Bookmark Ch"
    bm_data = f"unbm:{book_id}:{chapter}" if is_bookmarked else f"rd_bm:{book_id}:{chapter}"
    keyboard.append(
        [
            InlineKeyboardButton(bm_text, callback_data=bm_data),
            InlineKeyboardButton("📅 Reading Plan", callback_data="rd_pln"),
        ]
    )

    # Row 4: Hub & Menu
    keyboard.append(
        [
            InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ]
    )

    return InlineKeyboardMarkup(keyboard)


def build_reading_plan_keyboard(plan: dict[str, str], day: int) -> InlineKeyboardMarkup:
    """Builds interactive 1-tap reading buttons for today's reading plan portions."""
    keyboard = []

    # 1-Tap Read buttons for OT, NT, and Wisdom
    for portion_key, label_prefix in [
        ("ot", "📜 OT"),
        ("nt", "✝️ NT"),
        ("wisdom", "🕊️ Wisdom"),
    ]:
        portion_ref = plan.get(portion_key, "")
        if portion_ref:
            parts = portion_ref.rsplit(" ", 1)
            if len(parts) == 2 and parts[1].isdigit():
                b_query, ch_num = parts[0], int(parts[1])
                book = find_book(b_query)
                if book:
                    keyboard.append(
                        [
                            InlineKeyboardButton(
                                f"📖 Read {label_prefix}: {book.name} {ch_num}",
                                callback_data=f"rd_ch:{book.id}:{ch_num}:1",
                            )
                        ]
                    )

    keyboard.extend(
        [
            [
                InlineKeyboardButton(
                    "✅ Mark Today's Plan Completed", callback_data="rd_pln_done"
                )
            ],
            [
                InlineKeyboardButton("🎲 Random Chapter", callback_data="rd_rnd"),
                InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub"),
            ],
        ]
    )
    return InlineKeyboardMarkup(keyboard)


# ─────────────────────────────────────────────────────────────
# COMMAND & CALLBACK HANDLERS
# ─────────────────────────────────────────────────────────────

async def reading_menu_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Main entry point for the Bible Reading Section (/read, /reader, /bible, /chapter).
    Supports direct lookup: e.g. '/read John 3' or '/read Genesis'.
    """
    user_id = update.effective_user.id if update.effective_user else 0
    if user_id:
        db.register_or_update_user(
            user_id=user_id,
            username=update.effective_user.username,
            first_name=update.effective_user.first_name,
        )

    # Check if arguments were passed (e.g. /read John 3)
    if context and context.args:
        args_text = " ".join(context.args).strip()
        # Parse book and optional chapter
        parts = args_text.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].isdigit():
            book_query = parts[0]
            chapter_num = int(parts[1])
        else:
            book_query = args_text
            chapter_num = 1

        book = find_book(book_query)
        if book:
            await show_chapter_reader(
                update=update,
                context=context,
                book_id=book.id,
                chapter=chapter_num,
                page=1,
            )
            return

    # Render Reading Hub
    progress = db.get_reading_progress(user_id) if user_id else None
    last_book = progress.get("last_book", "Genesis") if progress else "Genesis"
    last_ch = progress.get("last_chapter", 1) if progress else 1
    ch_count = progress.get("chapters_read_count", 0) if progress else 0
    streak = progress.get("plan_streak", 0) if progress else 0

    hub_text = (
        "📖 <b>Bible Reading Hub & Reader</b>\n\n"
        "Immerse yourself in Scripture chapter by chapter. Browse the Old and New Testaments, "
        "follow your Daily Reading Plan, or resume where you left off.\n\n"
        "📊 <b>Your Reading Activity:</b>\n"
        f"• <b>Last Position:</b> {last_book} {last_ch}\n"
        f"• <b>Chapters Read:</b> <code>{ch_count}</code>\n"
        f"• <b>Daily Plan Streak:</b> <code>{streak} day(s) 🔥</code>\n\n"
        "<i>Select a testament or option below to begin reading:</i>"
    )

    keyboard = build_reading_hub_keyboard(user_id)

    if update.message:
        await update.message.reply_text(
            text=hub_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=hub_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )


async def reading_plan_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Displays today's 3-portion Bible reading plan (/plan)."""
    user_id = update.effective_user.id if update.effective_user else 0
    now = datetime.date.today()
    day_of_year = now.timetuple().tm_yday

    plan = get_daily_reading_plan(day_of_year)
    progress = db.get_reading_progress(user_id) if user_id else None
    streak = progress.get("plan_streak", 0) if progress else 0
    last_date = progress.get("last_plan_date", "") if progress else ""
    is_today_completed = (last_date == now.isoformat())

    status_badge = "✅ Completed for Today!" if is_today_completed else "⏳ In Progress"

    plan_text = (
        f"📅 <b>Daily Bible Reading Plan — Day {day_of_year} of 365</b>\n"
        f"<i>{now.strftime('%A, %B %d, %Y')}</i>\n\n"
        f"<b>Status:</b> {status_badge}\n"
        f"🔥 <b>Current Streak:</b> <code>{streak} day(s)</code>\n\n"
        "✨ <b>Today's Scripture Portions:</b>\n"
        f"• 📜 <b>Old Testament:</b> <code>{plan['ot']}</code>\n"
        f"• ✝️ <b>New Testament:</b> <code>{plan['nt']}</code>\n"
        f"• 🕊️ <b>Psalms & Proverbs:</b> <code>{plan['wisdom']}</code>\n\n"
        "<i>Tap any portion below to read the full chapter:</i>"
    )

    keyboard = build_reading_plan_keyboard(plan, day_of_year)

    if update.message:
        await update.message.reply_text(
            text=plan_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=plan_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )


async def show_chapter_reader(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    book_id: str,
    chapter: int,
    page: int = 1,
) -> None:
    """Fetches and renders a chapter page with navigation controls."""
    user_id = update.effective_user.id if update.effective_user else 0
    user = db.get_user(user_id) if user_id else None
    translation = user.get("preferred_translation", "web") if user else "web"

    book = get_book_by_id(book_id) or find_book(book_id)
    if not book:
        error_text = "❌ <b>Book not found.</b> Please return to the Reading Hub."
        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub")]]
        )
        if update.message:
            await update.message.reply_text(error_text, parse_mode="HTML", reply_markup=keyboard)
        elif update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(error_text, parse_mode="HTML", reply_markup=keyboard)
        return

    chapter = max(1, min(chapter, book.chapters))

    # Send temporary status if callback
    if update.callback_query:
        await update.callback_query.answer()

    chapter_data = await bible_service.get_chapter(
        book_query=book.id, chapter_num=chapter, translation=translation
    )

    if not chapter_data:
        error_text = f"❌ Could not load <b>{book.name} {chapter}</b>. Please try again."
        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("📖 Reading Hub", callback_data="rd_hub")]]
        )
        if update.message:
            await update.message.reply_text(error_text, parse_mode="HTML", reply_markup=keyboard)
        elif update.callback_query:
            await update.callback_query.edit_message_text(error_text, parse_mode="HTML", reply_markup=keyboard)
        return

    # Record progress in database
    if user_id:
        db.record_reading_position(
            user_id=user_id,
            book=book.name,
            book_id=book.id,
            chapter=chapter,
        )

    # Format chapter pages
    pages = bible_service.format_chapter_pages(chapter_data)
    total_pages = len(pages)
    page = max(1, min(page, total_pages))
    page_text = pages[page - 1]

    ref_str = f"{book.name} {chapter}"
    is_bm = db.is_bookmarked(user_id, ref_str) if user_id else False
    keyboard = build_chapter_reader_keyboard(
        book_id=book.id,
        chapter=chapter,
        current_page=page,
        total_pages=total_pages,
        is_bookmarked=is_bm,
    )

    if update.message:
        await update.message.reply_text(
            text=page_text,
            parse_mode="HTML",
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    elif update.callback_query:
        await update.callback_query.edit_message_text(
            text=page_text,
            parse_mode="HTML",
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )


async def reading_callback_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Router for all 'rd_' callback queries."""
    query = update.callback_query
    if not query or not query.data:
        return

    data = query.data
    user_id = update.effective_user.id if update.effective_user else 0

    # 1. Main Hub
    if data == "rd_hub":
        await reading_menu_command(update, context)
        return

    # 2. Daily Reading Plan
    if data == "rd_pln":
        await reading_plan_command(update, context)
        return

    # 3. Mark Plan Done
    if data == "rd_pln_done":
        now_str = datetime.date.today().isoformat()
        res = db.complete_daily_reading_plan(user_id, now_str)
        streak = res.get("streak", 1)
        if res.get("already_completed"):
            await query.answer("✅ You've already completed today's reading! Keep it up!", show_alert=True)
        else:
            await query.answer(f"🎉 Awesome! Reading plan completed for today! Streak: {streak} days 🔥", show_alert=True)
        await reading_plan_command(update, context)
        return

    # 4. Random Chapter
    if data == "rd_rnd":
        random_book = random.choice(BIBLE_BOOKS)
        random_ch = random.randint(1, random_book.chapters)
        await show_chapter_reader(update, context, random_book.id, random_ch, 1)
        return

    # 5. Testament / Popular selection (rd_t:ot, rd_t:nt, rd_t:pop)
    if data.startswith("rd_t:"):
        t_type = data.split(":", 1)[1]
        t_titles = {
            "ot": "📜 <b>Old Testament (39 Books)</b>\n\nSelect a category:",
            "nt": "✝️ <b>New Testament (27 Books)</b>\n\nSelect a category:",
            "pop": "🌟 <b>Popular & Beloved Books</b>\n\nChoose a book to read:",
        }
        text = t_titles.get(t_type, "📚 <b>Browse Books</b>")
        keyboard = build_testament_keyboard(t_type)
        await query.answer()
        await query.edit_message_text(
            text=text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
        return

    # 6. Category books list (rd_cat:<ot|nt>:<cat_idx>)
    if data.startswith("rd_cat:"):
        parts = data.split(":")
        if len(parts) >= 3:
            testament = parts[1]
            cat_idx = int(parts[2])
            cat_name, keyboard = build_category_books_keyboard(testament, cat_idx)
            await query.answer()
            await query.edit_message_text(
                text=f"📚 <b>{cat_name}</b>\n\nSelect a book to read chapters:",
                parse_mode="HTML",
                reply_markup=keyboard,
            )
            return

    # 7. Book chapter selector (rd_bk:<book_id>:<page>)
    if data.startswith("rd_bk:"):
        parts = data.split(":")
        if len(parts) >= 2:
            book_id = parts[1]
            page = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 1
            book = get_book_by_id(book_id)
            if book:
                keyboard = build_chapters_keyboard(book, page)
                await query.answer()
                await query.edit_message_text(
                    text=(
                        f"📖 <b>{book.name}</b> <i>({book.chapters} Chapters)</i>\n"
                        f"Category: {book.category} | Testament: {book.testament}\n\n"
                        "<i>Select a chapter number to begin reading:</i>"
                    ),
                    parse_mode="HTML",
                    reply_markup=keyboard,
                )
                return

    # 8. Chapter reader (rd_ch:<book_id>:<chapter>:<page>)
    if data.startswith("rd_ch:"):
        parts = data.split(":")
        if len(parts) >= 3:
            book_id = parts[1]
            chapter = int(parts[2])
            page = int(parts[3]) if len(parts) >= 4 and parts[3].isdigit() else 1
            await show_chapter_reader(update, context, book_id, chapter, page)
            return

    # 9. Bookmark chapter (rd_bm:<book_id>:<chapter>)
    if data.startswith("rd_bm:"):
        parts = data.split(":")
        if len(parts) >= 3:
            book_id = parts[1]
            chapter = int(parts[2])
            book = get_book_by_id(book_id)
            book_name = book.name if book else book_id.title()
            ref_str = f"{book_name} {chapter}"
            user = db.get_user(user_id) if user_id else None
            translation = user.get("preferred_translation", "web") if user else "web"

            db.add_bookmark(
                user_id=user_id,
                reference=ref_str,
                verse_text=f"Chapter {chapter} of {book_name}",
                translation=translation,
            )
            await query.answer(f"⭐ Saved {ref_str} to your bookmarks!", show_alert=False)
            await show_chapter_reader(update, context, book_id, chapter, 1)
            return

    await query.answer()
