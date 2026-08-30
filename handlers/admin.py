"""Admin tools: statistics, broadcast, and manual test dispatch."""

import asyncio
import logging
from telegram import Update
from telegram.ext import ContextTypes
from database import db
from config import Config
from scheduler import send_daily_verse_to_user

logger = logging.getLogger(__name__)


async def stats_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Displays bot statistics (Admin only or all if no admins configured)."""
    if not update.message:
        return

    user_id = update.effective_user.id
    if Config.ADMIN_IDS and not Config.is_admin(user_id):
        await update.message.reply_text("🔒 <i>This command is restricted to bot administrators.</i>", parse_mode="HTML")
        return

    stats = db.get_stats()
    msg = (
        "📊 <b>Daily Bible Verse Bot — Statistics</b>\n\n"
        f"👥 <b>Total Users:</b> {stats['total_users']}\n"
        f"🔔 <b>Active Subscribers:</b> {stats['active_subscribers']}\n"
        f"⭐ <b>Total Saved Bookmarks:</b> {stats['total_bookmarks']}\n"
    )
    await update.message.reply_text(msg, parse_mode="HTML")


async def testdaily_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Instantly delivers today's daily verse to test delivery formatting and buttons."""
    if not update.message:
        return

    user_id = update.effective_user.id
    await update.message.reply_text("🚀 <i>Dispatching test daily verse...</i>", parse_mode="HTML")
    success = await send_daily_verse_to_user(context.bot, user_id)
    if not success:
        await update.message.reply_text("❌ Failed to send test daily verse. Check bot logs for details.")


async def broadcast_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Broadcasts a message to all active subscribers (Admin only)."""
    if not update.message:
        return

    user_id = update.effective_user.id
    if Config.ADMIN_IDS and not Config.is_admin(user_id):
        await update.message.reply_text("🔒 <i>Admin privilege required.</i>", parse_mode="HTML")
        return

    if not context.args:
        await update.message.reply_text(
            "📢 <b>Please provide the message to broadcast.</b>\n\n"
            "<i>Example:</i> <code>/broadcast Happy Easter to all our subscribers!</code>",
            parse_mode="HTML",
        )
        return

    broadcast_text = " ".join(context.args)
    status_msg = await update.message.reply_text("⏳ <i>Starting broadcast...</i>", parse_mode="HTML")

    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE is_subscribed = 1")
        subscribers = [row[0] for row in cursor.fetchall()]

    sent_count = 0
    fail_count = 0

    for sub_id in subscribers:
        try:
            await context.bot.send_message(
                chat_id=sub_id,
                text=f"📢 <b>Announcement:</b>\n\n{broadcast_text}",
                parse_mode="HTML",
            )
            sent_count += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            logger.warning(f"Failed to broadcast to {sub_id}: {e}")
            fail_count += 1

    await status_msg.edit_text(
        f"✅ <b>Broadcast complete!</b>\n\n"
        f"• Sent successfully: <b>{sent_count}</b>\n"
        f"• Failed/Blocked: <b>{fail_count}</b>",
        parse_mode="HTML",
    )
