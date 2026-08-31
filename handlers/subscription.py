"""Subscription, timing, timezone, and translation preferences handlers."""

import logging
import re
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from database import db
from config import Config
from handlers.common import safe_send_or_edit_text

logger = logging.getLogger(__name__)


def build_settings_keyboard(user: dict) -> InlineKeyboardMarkup:
    """Generates an interactive settings control panel keyboard."""
    is_sub = bool(user.get("is_subscribed", 1))
    sub_toggle_text = "🔕 Turn OFF Daily Verses" if is_sub else "🔔 Turn ON Daily Verses"
    pref_time = user.get("preferred_time", "08:00")
    pref_trans = user.get("preferred_translation", "web").upper()
    tz_offset = user.get("timezone_offset", 0.0)
    tz_sign = "+" if tz_offset >= 0 else ""
    images_on = bool(user.get("images_enabled", 1))
    img_toggle_text = "🖼️ Sacred Icons: ON" if images_on else "📄 Text-Only Mode"

    keyboard = [
        [
            InlineKeyboardButton(
                sub_toggle_text, callback_data="cfg_toggle_sub"
            )
        ],
        [
            InlineKeyboardButton(
                f"⏰ Time: {pref_time}", callback_data="cfg_time_menu"
            ),
            InlineKeyboardButton(
                f"🌐 Version: {pref_trans}", callback_data="cfg_trans_menu"
            ),
        ],
        [
            InlineKeyboardButton(
                f"🌍 Timezone: UTC{tz_sign}{tz_offset:g}",
                callback_data="cfg_tz_menu",
            ),
            InlineKeyboardButton(
                img_toggle_text,
                callback_data="cfg_toggle_images",
            ),
        ],
        [
            InlineKeyboardButton("☀️ Today's Verse & Icon", callback_data="btn_today"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def settings_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Shows the user's current settings and interactive buttons to modify them."""
    user_id = update.effective_user.id if update.effective_user else 0
    if not user_id:
        return

    user = db.get_user(user_id)
    if not user:
        user = db.register_or_update_user(
            user_id=user_id,
            username=update.effective_user.username,
            first_name=update.effective_user.first_name,
        )

    is_sub = bool(user.get("is_subscribed", 1))
    status_emoji = "✅ Active" if is_sub else "❌ Inactive"
    pref_time = user.get("preferred_time", "08:00")
    pref_trans = user.get("preferred_translation", "web").upper()
    tz_offset = float(user.get("timezone_offset", 0.0))
    tz_str = f"UTC{'+' if tz_offset >= 0 else ''}{tz_offset:g}"
    images_on = bool(user.get("images_enabled", 1))
    images_status = "🖼️ Enabled (Orthodox Icons & Sanctuary Wallpapers)" if images_on else "📄 Disabled (Text-Only)"

    settings_text = (
        "⚙️ <b>Your Orthodox Daily Scripture Preferences</b>\n\n"
        f"• <b>Status:</b> {status_emoji}\n"
        f"• <b>Daily Delivery Time:</b> <code>{pref_time}</code>\n"
        f"• <b>Timezone:</b> <code>{tz_str}</code>\n"
        f"• <b>Translation:</b> <code>{pref_trans}</code>\n"
        f"• <b>Sacred Iconography:</b> {images_status}\n\n"
        "<i>Use the buttons below to change your preferences instantly:</i>"
    )

    keyboard = build_settings_keyboard(user)
    await safe_send_or_edit_text(
        update=update,
        text=settings_text,
        reply_markup=keyboard,
    )


async def subscribe_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Subscribes the user to daily verses."""
    if not update.message:
        return

    user_id = update.effective_user.id
    db.register_or_update_user(
        user_id=user_id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name,
    )
    db.set_subscription(user_id, True)
    user = db.get_user(user_id)
    time_str = user.get("preferred_time", "08:00") if user else "08:00"

    await update.message.reply_text(
        f"🔔 <b>Subscribed!</b> You will receive your daily verse every day at <b>{time_str}</b>.\n\n"
        f"To adjust your delivery time, use <code>/settime HH:MM</code> or tap <code>/settings</code>.",
        parse_mode="HTML",
    )


async def unsubscribe_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Unsubscribes the user from daily verses."""
    if not update.message:
        return

    user_id = update.effective_user.id
    db.set_subscription(user_id, False)

    await update.message.reply_text(
        "🔕 <b>Unsubscribed.</b> You will no longer receive automated daily verses.\n\n"
        "You can resubscribe anytime with <code>/subscribe</code> or continue using <code>/today</code> on demand!",
        parse_mode="HTML",
    )


async def set_time_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sets preferred delivery time."""
    if not update.message:
        return

    user_id = update.effective_user.id
    db.register_or_update_user(
        user_id=user_id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name,
    )

    if not context.args:
        await update.message.reply_text(
            "⏰ <b>Please provide a time in 24-hour HH:MM format.</b>\n\n"
            "<i>Examples:</i>\n"
            "• <code>/settime 07:00</code> (7:00 AM)\n"
            "• <code>/settime 08:30</code> (8:30 AM)\n"
            "• <code>/settime 21:00</code> (9:00 PM)",
            parse_mode="HTML",
        )
        return

    time_input = context.args[0].strip()
    match = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", time_input)
    if not match:
        await update.message.reply_text(
            "❌ <b>Invalid time format!</b> Please use 24-hour format like <code>08:00</code> or <code>19:30</code>.",
            parse_mode="HTML",
        )
        return

    hour, minute = match.groups()
    formatted_time = f"{int(hour):02d}:{int(minute):02d}"
    db.set_delivery_time(user_id, formatted_time)

    await update.message.reply_text(
        f"✅ <b>Delivery time updated!</b> Your daily verse will arrive at <b>{formatted_time}</b>.",
        parse_mode="HTML",
    )


async def timezone_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sets user timezone offset in hours."""
    if not update.message:
        return

    user_id = update.effective_user.id
    db.register_or_update_user(
        user_id=user_id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name,
    )

    if not context.args:
        await update.message.reply_text(
            "🌍 <b>Please specify your UTC timezone offset.</b>\n\n"
            "<i>Examples:</i>\n"
            "• <code>/timezone +3</code> (East Africa / Moscow / Riyadh)\n"
            "• <code>/timezone +1</code> (Central Europe / West Africa)\n"
            "• <code>/timezone 0</code> (UTC / London)\n"
            "• <code>/timezone -5</code> (US Eastern Time)\n"
            "• <code>/timezone -8</code> (US Pacific Time)\n"
            "• <code>/timezone +5.5</code> (India Standard Time)",
            parse_mode="HTML",
        )
        return

    tz_input = (
        context.args[0].replace("UTC", "").replace("GMT", "").replace("+", "")
    )
    try:
        offset = float(tz_input)
        if not (-12.0 <= offset <= 14.0):
            raise ValueError()
    except ValueError:
        await update.message.reply_text(
            "❌ <b>Invalid timezone offset!</b> Must be a number between -12 and +14 (e.g. <code>/timezone +3</code>).",
            parse_mode="HTML",
        )
        return

    sign = "+" if offset >= 0 else ""
    tz_str = f"UTC{sign}{offset:g}"
    db.set_timezone(user_id, offset, tz_str)

    await update.message.reply_text(
        f"✅ <b>Timezone updated to {tz_str}!</b> Your scheduled delivery time will now align with your local clock.",
        parse_mode="HTML",
    )


async def translation_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Sets user preferred Bible translation."""
    if not update.message:
        return

    user_id = update.effective_user.id
    db.register_or_update_user(
        user_id=user_id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name,
    )

    if not context.args:
        versions_list = "\n".join(
            f"• <code>{k}</code> — {v}"
            for k, v in Config.SUPPORTED_TRANSLATIONS.items()
        )
        await update.message.reply_text(
            f"🌐 <b>Supported Bible Translations:</b>\n\n{versions_list}\n\n"
            f"<i>Example:</i> <code>/translation kjv</code> or <code>/translation web</code>",
            parse_mode="HTML",
        )
        return

    trans_input = context.args[0].strip().lower()
    if trans_input not in Config.SUPPORTED_TRANSLATIONS:
        await update.message.reply_text(
            f"❌ <b>Unknown translation:</b> <code>{trans_input}</code>\n\n"
            f"Supported options: <code>{', '.join(Config.SUPPORTED_TRANSLATIONS.keys())}</code>",
            parse_mode="HTML",
        )
        return

    db.set_translation(user_id, trans_input)
    full_name = Config.SUPPORTED_TRANSLATIONS[trans_input]

    await update.message.reply_text(
        f"✅ <b>Translation changed to:</b> <b>{full_name}</b> (<code>{trans_input.upper()}</code>)",
        parse_mode="HTML",
    )


async def settings_callback_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handles settings menu inline buttons."""
    query = update.callback_query
    if not query or not query.data:
        return

    try:
        await query.answer()
    except Exception:
        pass

    user_id = update.effective_user.id if update.effective_user else 0
    if not user_id:
        return

    data = query.data

    if data == "cfg_toggle_sub":
        user = db.get_user(user_id) or {}
        new_state = not bool(user.get("is_subscribed", 1))
        db.set_subscription(user_id, new_state)
        try:
            await query.answer(
                "🔔 Daily verses enabled!" if new_state else "🔕 Daily verses paused."
            )
        except Exception:
            pass
        await settings_command(update, context)

    elif data == "cfg_toggle_images":
        user = db.get_user(user_id) or {}
        new_state = not bool(user.get("images_enabled", 1))
        db.set_images_enabled(user_id, new_state)
        try:
            await query.answer(
                "🖼️ Christian wallpapers enabled!" if new_state else "📄 Text-only mode enabled."
            )
        except Exception:
            pass
        await settings_command(update, context)

    elif data == "cfg_time_menu":
        times = ["06:00", "07:00", "08:00", "09:00", "12:00", "18:00", "20:00", "22:00"]
        keyboard = []
        row = []
        for t in times:
            row.append(InlineKeyboardButton(f"⏰ {t}", callback_data=f"sel_time:{t}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("🔙 Back to Settings", callback_data="btn_settings")])

        await safe_send_or_edit_text(
            update,
            "⏰ <b>Select Your Preferred Delivery Time:</b>\n\n"
            "Or type any custom time using <code>/settime HH:MM</code> (e.g. <code>/settime 07:45</code>)",
            InlineKeyboardMarkup(keyboard),
        )

    elif data.startswith("sel_time:"):
        chosen_time = data.split("sel_time:")[1]
        db.set_delivery_time(user_id, chosen_time)
        try:
            await query.answer(f"Delivery time set to {chosen_time}!")
        except Exception:
            pass
        await settings_command(update, context)

    elif data.startswith("sel_trans:"):
        chosen_code = data.split("sel_trans:")[1]
        db.set_translation(user_id, chosen_code)
        try:
            await query.answer(f"Translation set to {chosen_code.upper()}!")
        except Exception:
            pass
        await settings_command(update, context)

    elif data == "cfg_trans_menu":
        keyboard = []
        row = []
        for code, name in Config.SUPPORTED_TRANSLATIONS.items():
            short_title = name.split("(")[0].strip()
            row.append(InlineKeyboardButton(f"{code.upper()}: {short_title[:14]}", callback_data=f"sel_trans:{code}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("🔙 Back to Settings", callback_data="btn_settings")])

        await safe_send_or_edit_text(
            update,
            "🌐 <b>Choose Preferred Bible Translation:</b>",
            InlineKeyboardMarkup(keyboard),
        )

    elif data == "cfg_tz_menu":
        offsets = [
            ("-8", "UTC-8 (US Pacific)"),
            ("-5", "UTC-5 (US Eastern)"),
            ("0", "UTC+0 (London/GMT)"),
            ("+1", "UTC+1 (Central Europe)"),
            ("+2", "UTC+2 (Cairo/Johannesburg)"),
            ("+3", "UTC+3 (East Africa/Moscow)"),
            ("+5.5", "UTC+5:30 (India)"),
            ("+8", "UTC+8 (Singapore/Perth)"),
        ]
        keyboard = []
        row = []
        for val, label in offsets:
            row.append(InlineKeyboardButton(label, callback_data=f"sel_tz:{val}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("🔙 Back to Settings", callback_data="btn_settings")])

        await safe_send_or_edit_text(
            update,
            "🌍 <b>Select Your Timezone:</b>\n\n"
            "Or set any custom offset with <code>/timezone &lt;offset&gt;</code> (e.g. <code>/timezone +3</code>)",
            InlineKeyboardMarkup(keyboard),
        )

    elif data.startswith("sel_tz:"):
        chosen_tz = float(data.split("sel_tz:")[1])
        sign = "+" if chosen_tz >= 0 else ""
        tz_name = f"UTC{sign}{chosen_tz:g}"
        db.set_timezone(user_id, chosen_tz, tz_name)
        try:
            await query.answer(f"Timezone set to {tz_name}!")
        except Exception:
            pass
        await settings_command(update, context)
