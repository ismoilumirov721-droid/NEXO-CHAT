
"""
NEXO CHAT — Telegram community moderation bot for Render Web Services.
Required: BOT_TOKEN
Optional: ADMIN_IDS, COMMUNITY_CHAT_ID, COMMUNITY_INVITE_URL,
          WEBHOOK_PATH, WEBHOOK_SECRET, DB_PATH
Render provides: RENDER_EXTERNAL_URL and PORT.
"""
import logging
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from telegram import ChatPermissions, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "nexo_chat.sqlite3")
COMMUNITY_CHAT_ID = int(os.getenv("COMMUNITY_CHAT_ID", "0") or "0")
COMMUNITY_INVITE_URL = os.getenv("COMMUNITY_INVITE_URL", "").strip()
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "nexo-chat-webhook").strip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip() or None
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
PORT = int(os.getenv("PORT", "10000"))
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("nexo_chat")


def db_connect():
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with closing(db_connect()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                display_name TEXT NOT NULL DEFAULT '',
                interests TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                reported_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or user.id not in ADMIN_IDS:
        await update.effective_message.reply_text("Bu buyruq faqat adminlar uchun.")
        return

    with closing(db_connect()) as conn:
        users_count = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        reports_count = conn.execute(
            "SELECT COUNT(*) FROM reports"
        ).fetchone()[0]

    await update.effective_message.reply_text(
        f"📊 NEXO CHAT STATISTIKASI\n\n"
        today_users_count = conn.execute(
            "SELECT COUNT(*) FROM users WHERE date(created_at) = date('now')"
        ).fetchone()[0]       
        f"👥 Jami a'zolar: {users_count}\n"
        f"🆕 Bugun qo'shilganlar: {today_users_count}\n"
        f"🚨 Shikoyatlar: {reports_count}"
              )

def save_user(user_id: int, display_name: str = "") -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    with closing(db_connect()) as conn:
        conn.execute("""
            INSERT OR IGNORE INTO users (user_id, display_name, created_at)
            VALUES (?, ?, ?)
        """, (user_id, display_name[:60], created_at))
        conn.commit()


def get_profile(user_id: int) -> tuple[str, str]:
    with closing(db_connect()) as conn:
        row = conn.execute(
            "SELECT display_name, interests FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row if row else ("", "")


def set_profile_field(user_id: int, field: str, value: str) -> None:
    if field not in {"display_name", "interests"}:
        raise ValueError("Invalid profile field")
    save_user(user_id)
    with closing(db_connect()) as conn:
        conn.execute(f"UPDATE users SET {field} = ? WHERE user_id = ?", (value[:200], user_id))
        conn.commit()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def is_community_chat(chat_id: int) -> bool:
    return bool(COMMUNITY_CHAT_ID) and chat_id == COMMUNITY_CHAT_ID


def replied_user(update: Update):
    message = update.effective_message
    reply = message.reply_to_message if message else None
    if reply is None or reply.from_user is None or reply.from_user.is_bot:
        return None
    return reply.from_user.id


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return
    save_user(user.id, user.full_name)
    welcome = (
        "NEXO CHAT'ga xush kelibsiz!\n\n"
        "Bu — hurmat va xavfsizlik qoidalariga asoslangan hamjamiyat.\n"
        "A'zolar bilan faqat hamjamiyat guruhida muloqot qiling.\n\n"
        "Buyruqlar: /help, /rules, /profile"
    )
    if COMMUNITY_INVITE_URL:
        welcome += f"\n\nHamjamiyat havolasi: {COMMUNITY_INVITE_URL}"
    await message.reply_text(welcome)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message:
        await message.reply_text(
            "Buyruqlar:\n/start — botni boshlash\n/help — yordam\n/rules — qoidalar\n"
            "/profile — profilingiz\n/setname Ism — profil ismi\n"
            "/setinterests Matn — qiziqishlar\n"
            "/report — xabarga javob berib shikoyat\n"
            "/warn, /mute, /unmute, /ban, /unban — admin buyruqlari"
        )


async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message:
        await message.reply_text(
            "NEXO CHAT qoidalari:\n1. Barchaga hurmat bilan munosabatda bo'ling.\n"
            "2. Haqorat, tahdid va kamsitish taqiqlanadi.\n"
            "3. Spam va firibgarlik havolalarini tarqatmang.\n"
            "4. Boshqalarning shaxsiy ma'lumotlarini ulashmang.\n"
            "5. Shubhali holatlarni /report orqali bildiring."
        )


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return
    save_user(user.id, user.full_name)
    name, interests = get_profile(user.id)
    await message.reply_text(
        f"Profilingiz\nIsm: {name or user.full_name}\nQiziqishlar: {interests or 'Kiritilmagan'}"
    )


async def setname_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return
    value = " ".join(context.args).strip()
    if not value:
        await message.reply_text("Foydalanish: /setname Ism")
        return
    set_profile_field(user.id, "display_name", value)
    await message.reply_text("Profil ismi saqlandi.")


async def setinterests_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return
    value = " ".join(context.args).strip()
    if not value:
        await message.reply_text("Foydalanish: /setinterests Qiziqishlar")
        return
    set_profile_field(user.id, "interests", value)
    await message.reply_text("Qiziqishlaringiz saqlandi.")


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return
    target_id = replied_user(update)
    if target_id is None:
        await message.reply_text("Shikoyat uchun guruhdagi a'zo xabariga javob bering va /report yozing.")
        return
    if target_id == user.id:
        await message.reply_text("O'zingiz haqingizda shikoyat yubora olmaysiz.")
        return
    with closing(db_connect()) as conn:
        conn.execute("""
            INSERT INTO reports (reporter_id, reported_id, chat_id, message_id, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user.id, target_id, message.chat_id, message.reply_to_message.message_id,
              datetime.now(timezone.utc).isoformat()))
        conn.commit()
    await message.reply_text("Shikoyatingiz saqlandi.")
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                admin_id,
                f"Yangi shikoyat.\nYuboruvchi ID: {user.id}\nShikoyat qilingan ID: {target_id}\nGuruh ID: {message.chat_id}"
            )
        except Exception:
            logger.exception("Admin notification failed")


async def get_admin_target(update: Update):
    user, message = update.effective_user, update.effective_message
    if user is None or message is None:
        return None, None
    if not is_admin(user.id):
        await message.reply_text("Bu buyruq faqat bot adminlari uchun.")
        return None, None
    target_id = replied_user(update)
    if target_id is None:
        await message.reply_text("Buyruqni a'zoning xabariga javob qilib yuboring.")
        return None, None
    return target_id, message


async def warn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    target, message = await get_admin_target(update)
    if target is not None and message is not None:
        await message.reply_text(f"A'zo ({target}) ogohlantirildi.")


async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    target, message = await get_admin_target(update)
    if target is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.restrict_chat_member(
            message.chat_id, target, permissions=ChatPermissions(can_send_messages=False)
        )
        await message.reply_text(f"A'zo ({target}) cheklab qo'yildi.")
    except Exception:
        logger.exception("Mute failed")
        await message.reply_text("Cheklash amalga oshmadi. Bot admin huquqini tekshiring.")


async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    target, message = await get_admin_target(update)
    if target is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        permissions = ChatPermissions(
            can_send_messages=True, can_send_audios=True, can_send_documents=True,
            can_send_photos=True, can_send_videos=True, can_send_video_notes=True,
            can_send_voice_notes=True, can_send_polls=True,
            can_send_other_messages=True, can_add_web_page_previews=True
        )
        await context.bot.restrict_chat_member(message.chat_id, target, permissions=permissions)
        await message.reply_text(f"A'zo ({target}) cheklovi olib tashlandi.")
    except Exception:
        logger.exception("Unmute failed")
        await message.reply_text("Cheklovni olib tashlab bo'lmadi. Bot admin huquqini tekshiring.")


async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    target, message = await get_admin_target(update)
    if target is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.ban_chat_member(message.chat_id, target)
        await message.reply_text(f"A'zo ({target}) guruhdan chiqarildi.")
    except Exception:
        logger.exception("Ban failed")
        await message.reply_text("Ban amalga oshmadi. Bot admin huquqini tekshiring.")


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    target, message = await get_admin_target(update)
    if target is None or message is None:
        return
    if not is_community_chat(message.chat_id):
        await message.reply_text("Bu buyruq sozlangan hamjamiyat guruhida ishlaydi.")
        return
    try:
        await context.bot.unban_chat_member(message.chat_id, target, only_if_banned=True)
        await message.reply_text(f"A'zo ({target}) ban holatidan chiqarildi.")
    except Exception:
        logger.exception("Unban failed")
        await message.reply_text("Ban bekor qilinmadi. Bot admin huquqini tekshiring.")


async def private_message_guard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None:
        save_user(user.id, user.full_name)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled update error: %s", context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing.")
    if not RENDER_EXTERNAL_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL is missing; this file is for Render Web Service.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", WEBHOOK_PATH):
        raise RuntimeError("WEBHOOK_PATH may contain only letters, numbers, _ and -.")

    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
          
    app.add_handler(CommandHandler("rules", rules_command))
    app.add_handler(CommandHandler("profile", profile_command))
    app.add_handler(CommandHandler("stats", stats_command))      
    app.add_handler(CommandHandler("setname", setname_command))
    app.add_handler(CommandHandler("setinterests", setinterests_command))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(CommandHandler("warn", warn_command))
    app.add_handler(CommandHandler("mute", mute_command))
    app.add_handler(CommandHandler("unmute", unmute_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, private_message_guard))
    app.add_error_handler(error_handler)

    webhook_url = f"{RENDER_EXTERNAL_URL}/{WEBHOOK_PATH}"
    logger.info("Starting webhook service on port %s", PORT)
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=WEBHOOK_PATH,
        webhook_url=webhook_url,
        secret_token=WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
