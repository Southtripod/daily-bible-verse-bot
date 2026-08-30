"""Start and Help command handlers."""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database import db


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Creates the main interactive menu keyboard."""
    keyboard = [
        [
            InlineKeyboardButton("📖 Read Bible", callback_data="rd_hub"),
            InlineKeyboardButton("☀️ Today's Verse", callback_data="btn_today"),
        ],
        [
            InlineKeyboardButton("📅 Reading Plan", callback_data="rd_pln"),
            InlineKeyboardButton("🎲 Random Verse", callback_data="btn_random"),
        ],
        [
            InlineKeyboardButton("📚 By Topic", callback_data="btn_topics"),
            InlineKeyboardButton("⭐ My Bookmarks", callback_data="btn_my_bookmarks"),
        ],
        [
            InlineKeyboardButton("⚙️ Settings & Time", callback_data="btn_settings"),
            InlineKeyboardButton("ℹ️ Help Guide", callback_data="btn_help"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /start command."""
    user = update.effective_user
    chat_id = update.effective_chat.id if update.effective_chat else 0

    if user:
        db.register_or_update_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
        )

    first_name = user.first_name if user else "Friend"

    welcome_text = (
        f"🙏 <b>Grace and peace to you, {first_name}!</b>\n\n"
        "Welcome to your <b>Daily Bible Verse & Reader Bot</b>. Start each day inspired by God's Word.\n\n"
        "✨ <b>What I can do for you:</b>\n"
        "• 📖 <b>Bible Reader</b> — Read chapter-by-chapter across all 66 books\n"
        "• 📅 <b>Daily Reading Plan</b> — Follow a 365-day plan with streak tracking\n"
        "• ☀️ <b>Daily Verses</b> — Uplifting scripture delivered at your chosen time\n"
        "• 🔍 <b>Lookup any passage</b> (e.g. <code>/verse John 3:16</code> or <code>/read Romans 8</code>)\n"
        "• 🎲 <b>Random verses</b> for instant encouragement\n"
        "• 📚 <b>Verses by Topic</b> (Faith, Peace, Hope, Love...)\n"
        "• ⭐ <b>Save & Bookmark</b> your favorite scriptures\n"
        "• 🌐 <b>Multiple Translations</b> (WEB, KJV, BBE, etc.)\n\n"
        "<i>Tap a button below or type a command to get started!</i>"
    )

    if update.message:
        await update.message.reply_text(
            text=welcome_text,
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard(),
        )
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=welcome_text,
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard(),
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /help command."""
    help_text = (
        "📖 <b>Daily Bible Verse Bot — Commands & Guide</b>\n\n"
        "<b>Bible Reader & Reading Plans:</b>\n"
        "• <code>/read</code> or <code>/bible</code> — Open interactive Bible Reader\n"
        "• <code>/read &lt;book&gt; [chapter]</code> — Read a chapter (e.g. <code>/read John 1</code>)\n"
        "• <code>/plan</code> — Daily 3-portion reading plan with streak tracker\n\n"
        "<b>Scripture Commands:</b>\n"
        "• <code>/today</code> or <code>/daily</code> — Get today's Verse of the Day\n"
        "• <code>/verse &lt;reference&gt;</code> — Look up any verse (e.g. <code>/verse Psalm 23:1-4</code>)\n"
        "• <code>/random</code> — Receive a random inspirational verse\n"
        "• <code>/topic</code> — Browse scripture by topics & themes\n"
        "• <code>/search &lt;keyword&gt;</code> — Search for verses containing words\n\n"
        "<b>Favorites & Bookmarks:</b>\n"
        "• <code>/bookmarks</code> — View your saved favorite verses\n"
        "• <code>/save &lt;reference&gt;</code> — Bookmark a verse by reference\n\n"
        "<b>Delivery & Notification Settings:</b>\n"
        "• <code>/subscribe</code> — Turn daily morning delivery ON\n"
        "• <code>/unsubscribe</code> — Turn daily notifications OFF\n"
        "• <code>/settime HH:MM</code> — Set your delivery time (e.g. <code>/settime 07:30</code>)\n"
        "• <code>/timezone &lt;offset&gt;</code> — Set your timezone (e.g. <code>/timezone +3</code> or <code>/timezone -5</code>)\n"
        "• <code>/translation &lt;version&gt;</code> — Set translation (e.g. <code>/translation kjv</code> or <code>web</code>)\n"
        "• <code>/settings</code> — View and customize your profile\n"
    )

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📖 Read Bible", callback_data="rd_hub")],
            [InlineKeyboardButton("☀️ Today's Verse", callback_data="btn_today")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu")],
        ]
    )

    if update.message:
        await update.message.reply_text(
            text=help_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=help_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
