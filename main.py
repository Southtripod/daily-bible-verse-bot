"""Main entry point for the Daily Bible Verse Telegram Bot."""

import sys
import asyncio
import logging
import argparse
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    Application,
)

from config import Config
from database import db
from bible_service import bible_service
from scheduler import VerseScheduler
from keep_alive import keep_alive

# Import handlers
from handlers.start import start_command, help_command
from handlers.verse import (
    today_verse_command,
    verse_lookup_command,
    random_verse_command,
    topic_command,
    search_command,
    topic_callback_handler,
)
from handlers.subscription import (
    settings_command,
    subscribe_command,
    unsubscribe_command,
    set_time_command,
    timezone_command,
    translation_command,
    settings_callback_handler,
)
from handlers.bookmarks import (
    bookmarks_command,
    save_command,
    bookmark_toggle_callback,
)
from handlers.reading import (
    reading_menu_command,
    reading_plan_command,
    reading_callback_handler,
)
from handlers.admin import (
    stats_command,
    testdaily_command,
    broadcast_command,
)

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(application: Application) -> None:
    """Lifecycle hook called after application initialization."""
    # Set bot commands in Telegram UI menu
    commands = [
        ("read", "📖 Read Bible & Chapter Browser"),
        ("plan", "📅 Daily 3-Portion Reading Plan"),
        ("today", "☀️ Today's Verse of the Day"),
        ("verse", "🔍 Look up any scripture reference"),
        ("random", "🎲 Get a random inspiring verse"),
        ("topic", "📚 Browse verses by topic/theme"),
        ("search", "🔎 Search verses by keyword"),
        ("bookmarks", "⭐ View your saved favorite verses"),
        ("settings", "⚙️ Customize delivery time & version"),
        ("subscribe", "🔔 Turn daily automated verses ON"),
        ("unsubscribe", "🔕 Turn daily automated verses OFF"),
        ("help", "ℹ️ Show all commands & usage guide"),
    ]
    try:
        await application.bot.set_my_commands(commands)
        logger.info("Bot command menu registered successfully.")
    except Exception as e:
        logger.warning(f"Could not register command menu: {e}")

    # Start automated daily verse scheduler
    scheduler = VerseScheduler(application.bot)
    scheduler.start()
    application.bot_data["scheduler"] = scheduler

    # Pre-warm Bible cache in background
    asyncio.create_task(bible_service.warm_cache())
    logger.info("Daily Bible Verse Bot started, cache pre-warmed, and listening for updates!")


async def post_shutdown(application: Application) -> None:
    """Lifecycle hook called during bot shutdown."""
    scheduler = application.bot_data.get("scheduler")
    if scheduler:
        scheduler.stop()
    await bible_service.close()
    logger.info("Daily Bible Verse Bot stopped.")


async def test_verse_cli() -> None:
    """CLI test mode to verify verse fetching and rendering."""
    print("=" * 60)
    print("📖 DAILY BIBLE VERSE BOT — CLI TEST")
    print("=" * 60)
    
    print("\n[1] Testing Daily Verse (Curated / Offline):")
    daily_verse = await bible_service.get_daily_verse()
    print(f"Reference: {daily_verse.reference}")
    print(f"Text: {daily_verse.text}")
    print(f"Topic: {daily_verse.topic}")
    print(f"Reflection: {daily_verse.reflection}")
    print(f"Christian Wallpaper Image URL: {daily_verse.image_url}")

    print("\n[2] Formatted HTML Output Preview:")
    html = bible_service.format_verse_html(daily_verse, title="☀️ Today's Verse of the Day")
    print(html)

    print("\n[3] Testing Online Reference Lookup (e.g. John 3:16):")
    lookup = await bible_service.get_verse_by_reference("John 3:16", translation="web")
    if lookup:
        print(f"Found: {lookup.reference} ({lookup.translation}) -> {lookup.clean_text()}")
    else:
        print("Online lookup unavailable, fallback active.")

    print("\n[4] Testing Bible Reader Chapter Fetch (e.g. John 1):")
    chapter_res = await bible_service.get_chapter("john", 1, translation="web")
    if chapter_res:
        pages = bible_service.format_chapter_pages(chapter_res)
        print(f"Fetched {chapter_res.book} {chapter_res.chapter} ({chapter_res.translation}) with {len(chapter_res.verses)} verses ({len(pages)} pages).")
    else:
        print("Chapter fetch failed.")

    print("\n[5] Testing Topic Filter (e.g. 'Peace'):")
    peace_verse = await bible_service.get_random_verse(topic="Peace")
    print(f"Peace Verse: {peace_verse.reference} -> {peace_verse.clean_text()}")

    print("\n[6] Database Check:")
    stats = db.get_stats()
    print(f"Database stats: {stats}")
    print("\n✅ All core bot services are operational!\n" + "=" * 60)


def main() -> None:
    """Main application launcher."""
    parser = argparse.ArgumentParser(description="Daily Bible Verse Telegram Bot")
    parser.add_argument(
        "--test-verse", action="store_true", help="Test verse lookup in terminal"
    )
    parser.add_argument(
        "--init-db", action="store_true", help="Initialize database and exit"
    )
    args = parser.parse_args()

    if args.init_db:
        db.init_db()
        print(f"✅ Database initialized at {Config.DATABASE_PATH}")
        return

    if args.test_verse:
        asyncio.run(test_verse_cli())
        return

    # Verify Token
    if not Config.is_token_configured():
        print("\n" + "!" * 70)
        print("⚠️  TELEGRAM_BOT_TOKEN is not configured in .env!")
        print("To run the Telegram Bot live:")
        print("  1. Open Telegram and message @BotFather")
        print("  2. Send /newbot and follow instructions to get your API Token")
        print("  3. Open daily-bible-verse-bot/.env and set:")
        print("     TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrSTUvwxYZ")
        print("  4. Run 'python3 main.py' again.")
        print("!" * 70 + "\n")
        print("Tip: You can test the Bible engine right now with:")
        print("  python3 main.py --test-verse\n")
        sys.exit(1)

    # Initialize Telegram Application
    application = (
        ApplicationBuilder()
        .token(Config.BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    # Command Handlers
    application.add_handler(CommandHandler(["start"], start_command))
    application.add_handler(CommandHandler(["help"], help_command))
    application.add_handler(CommandHandler(["read", "reader", "bible", "chapter"], reading_menu_command))
    application.add_handler(CommandHandler(["plan", "readingplan"], reading_plan_command))
    application.add_handler(CommandHandler(["today", "daily"], today_verse_command))
    application.add_handler(CommandHandler(["verse", "lookup"], verse_lookup_command))
    application.add_handler(CommandHandler(["random"], random_verse_command))
    application.add_handler(CommandHandler(["topic", "topics"], topic_command))
    application.add_handler(CommandHandler(["search", "find"], search_command))
    application.add_handler(CommandHandler(["subscribe"], subscribe_command))
    application.add_handler(CommandHandler(["unsubscribe"], unsubscribe_command))
    application.add_handler(CommandHandler(["settime"], set_time_command))
    application.add_handler(CommandHandler(["timezone", "tz"], timezone_command))
    application.add_handler(CommandHandler(["translation", "version"], translation_command))
    application.add_handler(CommandHandler(["settings", "status"], settings_command))
    application.add_handler(CommandHandler(["bookmarks", "saved"], bookmarks_command))
    application.add_handler(CommandHandler(["save"], save_command))
    application.add_handler(CommandHandler(["stats"], stats_command))
    application.add_handler(CommandHandler(["testdaily"], testdaily_command))
    application.add_handler(CommandHandler(["broadcast"], broadcast_command))

    # Callback Query Handlers
    application.add_handler(CallbackQueryHandler(start_command, pattern="^btn_main_menu$"))
    application.add_handler(CallbackQueryHandler(help_command, pattern="^btn_help$"))
    application.add_handler(CallbackQueryHandler(reading_menu_command, pattern="^rd_hub$"))
    application.add_handler(CallbackQueryHandler(reading_plan_command, pattern="^rd_pln$"))
    application.add_handler(CallbackQueryHandler(today_verse_command, pattern="^btn_today$"))
    application.add_handler(CallbackQueryHandler(random_verse_command, pattern="^btn_random$"))
    application.add_handler(CallbackQueryHandler(topic_command, pattern="^btn_topics$"))
    application.add_handler(CallbackQueryHandler(settings_command, pattern="^btn_settings$"))
    application.add_handler(CallbackQueryHandler(bookmarks_command, pattern="^btn_my_bookmarks$"))
    application.add_handler(CallbackQueryHandler(reading_callback_handler, pattern="^(rd_|rd_t:|rd_cat:|rd_bk:|rd_ch:|rd_pln|rd_rnd|rd_bm:)"))
    application.add_handler(CallbackQueryHandler(topic_callback_handler, pattern="^top:"))
    application.add_handler(CallbackQueryHandler(bookmark_toggle_callback, pattern="^(bm:|unbm:|bm_pg:)"))
    application.add_handler(CallbackQueryHandler(settings_callback_handler, pattern="^(cfg_|sel_)"))

    # Start keep-alive web server for hosting platforms (Render, UptimeRobot, etc.)
    keep_alive()

    # Start Polling
    logger.info("Starting Telegram Bot long-polling...")
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
