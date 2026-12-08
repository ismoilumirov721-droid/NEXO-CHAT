"""
NEXO CHAT — simple moderated community Telegram bot
Python: 3.10+
Dependencies: python-telegram-bot>=21,<23

Required environment variable:
    BOT_TOKEN

Optional:
    ADMIN_IDS=123456789,987654321
    COMMUNITY_CHAT_ID=-1001234567890
    COMMUNITY_INVITE_URL=https://t.me/your_group
"""

import logging
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Optional

from telegram import ChatPermissions, Update
from telegram.constants import ChatType
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "nexo_chat.sqlite3")
COMMUNITY_CHAT_ID = int(os.getenv("COMMUNITY_CHAT_ID", "0") or "0")
COMMUNITY_INVITE_URL = os.getenv("COMMUNITY_INVITE_URL", "").strip()

ADMIN_IDS = {
    int(value.strip())
    for value in os.getenv("ADMIN_IDS", "").split(",")
    if value.strip().isdigit()
}

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("nexo_chat")


def database_connection():
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with closing(database_connection()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                display_name TEXT NOT NULL DEFAULT '',
                interests TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                reported_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_user(user_id: int, display_name: str = "") -> None:
    now = datetime.now(timezone.utc).isoformat()
    with closing(database_connection()) as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, display_name, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET display_name = excluded.display_name
            """,
            (user_id, display_name[:60], now),
        )
        conn.commit()


def get_profile(user_id: int) -> Optional[tuple]:
    with closing(database_connection()) as conn:
        row = conn.execute(
            "SELECT display_name, interests FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return row


def set_profile_field(user_id: int, field: str, value: str) -> None:
    if field not in {"display_name", "interests"}:
        raise ValueError("Unsupported profile field")
    save_user(user_id)
    with closing(database_connection()) as conn:
        conn.execute(
            f"UPDATE users SET {field} = ? WHERE user_id = ?",
            (value[:200], user_id),
        )
        conn.commit()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def is_community_chat(chat_id: int) -> bool:
    return bool(COMMUNITY_CHAT_ID) and chat_id == COMMUNITY_CHAT_ID


def replied_user(update: Update) -> Optional[int]:
    message = update.effective_message
    reply = message.reply_to_message if message else None
    if not reply or not reply.from_user or reply.from_user.is_bot:
        return None
    return reply.from_user.id


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return

    save_user(user.id, user.full_name)
    text = (
        "NEXO CHAT'ga xush kelibsiz!\n\n"
        "Bu — hurmat va xavfsizlik qoidalariga asoslangan hamjamiyat.\n"
        "A'zolar bilan faqat hamjamiyat guruhida muloqot qiling.\n\n"
        "Buyruqlar: /help, /rules, /profile"
    )
    if COMMUNITY_INVITE_URL:
        text += f"\n\nHamjamiyat havolasi: {COMMUNITY_INVITE_URL}"
    await message.reply_text(text)


async def help_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    if message is None:
        return
    await message.reply_text(
        "Buyruqlar:\n"
        "/start — botni boshlash\n"
        "/help — yordam\n"
        "/rules — hamjamiyat qoidalari\n"
        "/profile — profilingiz\n"
        "/setname Ism — profilingizdagi ism\n"
        "/setinterests Matn — qiziqishlaringiz\n"
        "/report — xabarga javob berib shikoyat yuborish\n"
        "/warn — admin: javob berilgan a'zoga ogohlantirish\n"
        "/mute — admin: javob berilgan a'zoni vaqtincha cheklash\n"
        "/unmute — admin: cheklovni olib tashlash\n"
        "/ban — admin: a'zoni guruhdan chiqarish\n"
        "/unban — admin: ban bekor qilish"
    )


async def rules_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    if message is None:
        return
    await message.reply_text(
        "NEXO CHAT qoidalari:\n"
        "1. Barchaga hurmat bilan munosabatda bo'ling.\n"
        "2. Haqorat, tahdid va kamsitishga yo'l qo'yilmaydi.\n"
        "3. Spam va firibgarlik havolalarini tarqatmang.\n"
        "4. Boshqalarning shaxsiy ma'lumotlarini ulashmang.\n"
        "5. Shubhali holatlarni /report orqali adminlarga bildiring."
    )


async def profile_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return

    save_user(user.id, user.full_name)
    profile = get_profile(user.id)
    name, interests = profile if profile else ("", "")
    await message.reply_text(
        f"Profilingiz\nIsm: {name or user.full_name}\n"
        f"Qiziqishlar: {interests or 'Kiritilmagan'}"
    )


async def setname_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return
    value = " ".join(context.args).strip()
    if not value:
        await message.reply_text("Foydalanish: /setname Ism")
        return
    set_profile_field(user.id, "display_name", value)
    await message.reply_text("Profil ismi saqlandi.")


async def setinterests_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return
    value = " ".join(context.args).strip()
    if not value:
        await message.reply_text("Foydalanish: /setinterests Qiziqishlar")
        return
    set_profile_field(user.id, "interests", value)
    await message.reply_text("Qiziqishlaringiz saqlandi.")


async def report_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return

    target_id = replied_user(update)
    if target_id is None:
        await message.reply_text(
            "Shikoyat yuborish uchun guruhda a'zoning xabariga javob bering "
            "va /report yozing."
        )
        return
    if target_id == user.id:
        await message.reply_text("O'zingiz haqingizda shikoyat yubora olmaysiz.")
        return

    with closing(database_connection()) as conn:
        conn.execute(
            """
            INSERT INTO reports
                (reporter_id, reported_id, chat_id, message_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user.id,
                target_id,
                message.chat_id,
                message.reply_to_message.message_id,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()

    await message.reply_text("Shikoyatingiz adminlar ko'rib chiqishi uchun saqlandi.")
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                admin_id,
                f"Yangi shikoyat.\nYuboruvchi ID: {user.id}\n"
                f"Shikoyat qilingan ID: {target_id}\n"
                f"Guruh ID: {message.chat_id}",
            )
        except Exception:
            logger.exception("Could not notify admin %s", admin_id)


async def admin_target(
    update: Update,
) -> tuple[Optional[int], Optional[object], Optional[object]]:
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return None, message, user
    if not is_admin(user.id):
        await message.reply_text("Bu buyruq faqat bot adminlari uchun.")
        return None, message, user
    target_id = replied_user(update)
    if target_id is None:
        await message.reply_text("Buyruqni a'zoning xabariga javob qilib yuboring.")
        return None, message, user
    return target_id, message, user


async def warn_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    target_id, message, _ = await admin_target(update)
    if target_id is None or message is None:
        return
    await message.reply_text(f"A'zo ({target_id}) admin tomonidan ogohlantirildi.")


async def mute_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    target_id, message, _ = await admin_target(update)
    if target_id is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.restrict_chat_member(
            chat_id=message.chat_id,
            user_id=target_id,
            permissions=ChatPermissions(can_send_messages=False),
        )
        await message.reply_text(f"A'zo ({target_id}) vaqtincha cheklab qo'yildi.")
    except Exception:
        logger.exception("Mute failed")
        await message.reply_text("Cheklash amalga oshmadi. Bot admin huquqini tekshiring.")


async def unmute_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    target_id, message, _ = await admin_target(update)
    if target_id is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.restrict_chat_member(
            chat_id=message.chat_id,
            user_id=target_id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_audios=True,
                can_send_documents=True,
                can_send_photos=True,
                can_send_videos=True,
                can_send_video_notes=True,
                can_send_voice_notes=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            ),
        )
        await message.reply_text(f"A'zo ({target_id}) cheklovi olib tashlandi.")
    except Exception:
        logger.exception("Unmute failed")
        await message.reply_text("Cheklovni olib tashlab bo'lmadi. Bot admin huquqini tekshiring.")


async def ban_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    target_id, message, _ = await admin_target(update)
    if target_id is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.ban_chat_member(message.chat_id, target_id)
        await message.reply_text(f"A'zo ({target_id}) guruhdan chiqarildi.")
    except Exception:
        logger.exception("Ban failed")
        await message.reply_text("Ban amalga oshmadi. Bot admin huquqini tekshiring.")


async def unban_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    target_id, message, _ = await admin_target(update)
    if target_id is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.unban_chat_member(
            chat_id=message.chat_id,
            user_id=target_id,
            only_if_banned=True,
        )
        await message.reply_text(f"A'zo ({target_id}) ban holatidan chiqarildi.")
    except Exception:
        logger.exception("Unban failed")
        await message.reply_text("Ban bekor qilinmadi. Bot admin huquqini tekshiring.")


async def private_message_guard(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Save users who contact the bot; the bot does not relay private messages."""
    user = update.effective_user
    if user is not None:
        save_user(user.id, user.full_name)


async def error_handler(
    update: object, context: ContextTypes.DEFAULT_TYPE
) -> None:
    logger.exception("Unhandled bot error", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing.")

    init_db()
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("rules", rules_command))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler("setname", setname_command))
    application.add_handler(CommandHandler("setinterests", setinterests_command))
    application.add_handler(CommandHandler("report", report_command))
    application.add_handler(CommandHandler("warn", warn_command))
    application.add_handler(CommandHandler("mute", mute_command))
    application.add_handler(CommandHandler("unmute", unmute_command))
    application.add_handler(CommandHandler("ban", ban_command))
    application.add_handler(CommandHandler("unban", unban_command))
    application.add_handler(
        MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, private_message_guard)
    )
    application.add_error_handler(error_handler)

    logger.info("NEXO CHAT bot is starting.")
    application.run_polling()


if __name__ == "__main__":
    main()
