"""Start and Help command handlers infused with Orthodox Christian iconography and tradition."""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database import db
from handlers.common import safe_send_or_edit_text


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Creates the main interactive Orthodox menu keyboard."""
    keyboard = [
        [
            InlineKeyboardButton("☀️ Today's Verse & Icon", callback_data="btn_today"),
            InlineKeyboardButton("📖 Read Holy Scripture", callback_data="rd_hub"),
        ],
        [
            InlineKeyboardButton("📅 3-Portion Reading Plan", callback_data="rd_pln"),
            InlineKeyboardButton("🎲 Random Scripture", callback_data="btn_random"),
        ],
        [
            InlineKeyboardButton("📚 Spiritual Themes", callback_data="btn_topics"),
            InlineKeyboardButton("⭐ Saved Verses", callback_data="btn_my_bookmarks"),
        ],
        [
            InlineKeyboardButton("⚙️ Settings & Prayers", callback_data="btn_settings"),
            InlineKeyboardButton("ℹ️ Orthodox Guide", callback_data="btn_help"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /start command with Orthodox greeting and sacred vibes."""
    user = update.effective_user

    if user:
        db.register_or_update_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
        )

    first_name = user.first_name if user else "Beloved in Christ"

    welcome_text = (
        f"☦️ <b>Peace and Blessings be upon you, {first_name}!</b>\n\n"
        "Welcome to the <b>Orthodox Daily Bible Verse & Scripture Reader</b>.\n\n"
        "<i>«In the beginning was the Word, and the Word was with God, and the Word was God.» — John 1:1</i>\n\n"
        "🕯️ <b>Daily Scripture & Spiritual Nutrition:</b>\n"
        "• ☀️ <b>Daily Verse & Sacred Icon</b> — Receive inspiring scripture with Orthodox icons\n"
        "• 📖 <b>Holy Bible Reader</b> — Browse and read chapter-by-chapter\n"
        "• 📅 <b>3-Portion Reading Plan</b> — Daily journey through Old & New Testaments\n"
        "• 🔍 <b>Scripture Lookup</b> — (e.g. <code>/verse John 3:16</code> or <code>/read Psalm 23</code>)\n"
        "• 🎲 <b>Random Holy Scripture</b> — For instant spiritual uplifting\n"
        "• 📚 <b>Spiritual Themes</b> — Faith, Peace, Repentance, Love, Hope, Wisdom\n"
        "• ⭐ <b>Spiritual Treasury</b> — Save your favorite verses to memory\n"
        "• 🌐 <b>Multiple Translations</b> — WEB, KJV, and more\n\n"
        "<i>«Lord Jesus Christ, Son of God, have mercy on us.»</i> ☦️\n\n"
        "<i>Tap a button below to begin:</i>"
    )

    await safe_send_or_edit_text(
        update=update,
        text=welcome_text,
        reply_markup=get_main_menu_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /help command with Orthodox Christian guidance."""
    help_text = (
        "☦️ <b>Orthodox Daily Bible Verse Bot — Guide & Commands</b>\n\n"
        "<b>📖 Holy Scripture Reader & Plans:</b>\n"
        "• <code>/read</code> — Open interactive Holy Scripture Reader\n"
        "• <code>/read &lt;book&gt; [chapter]</code> — Read a chapter (e.g. <code>/read John 1</code>)\n"
        "• <code>/plan</code> — Daily 3-portion reading plan with streak tracker\n\n"
        "<b>☀️ Daily Verses & Contemplation:</b>\n"
        "• <code>/today</code> or <code>/daily</code> — Today's Verse of the Day with Sacred Icon\n"
        "• <code>/verse &lt;reference&gt;</code> — Look up scripture (e.g. <code>/verse Psalm 23:1-4</code>)\n"
        "• <code>/random</code> — Receive a random inspirational verse\n"
        "• <code>/topic</code> — Browse by spiritual theme (Faith, Peace, Love, Hope...)\n"
        "• <code>/search &lt;keyword&gt;</code> — Search scripture by keywords\n\n"
        "<b>⭐ Spiritual Treasury & Bookmarks:</b>\n"
        "• <code>/bookmarks</code> — View your saved favorite verses\n"
        "• <code>/save &lt;reference&gt;</code> — Save a verse to your treasury\n\n"
        "<b>⚙️ Prayer & Delivery Times:</b>\n"
        "• <code>/subscribe</code> — Turn automated daily delivery ON\n"
        "• <code>/unsubscribe</code> — Turn automated delivery OFF\n"
        "• <code>/settime HH:MM</code> — Set delivery time (e.g. <code>/settime 07:00</code>)\n"
        "• <code>/timezone &lt;offset&gt;</code> — Set local timezone (e.g. <code>/timezone +3</code>)\n"
        "• <code>/translation &lt;version&gt;</code> — Set preferred version (e.g. <code>/translation kjv</code>)\n"
        "• <code>/settings</code> — Customize your preferences & icon wallpapers\n\n"
        "<i>«Glory to God for all things!» — St. John Chrysostom ☦️</i>"
    )

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("☀️ Today's Verse & Icon", callback_data="btn_today")],
            [InlineKeyboardButton("📖 Read Holy Scripture", callback_data="rd_hub")],
            [InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu")],
        ]
    )

    await safe_send_or_edit_text(
        update=update,
        text=help_text,
        reply_markup=keyboard,
    )
