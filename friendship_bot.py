"""
NEXO CHAT — moderated friendship community bot
Compatible with python-telegram-bot 21.x and SQLite.

Required:
BOT_TOKEN

Optional:
DB_PATH                 SQLite file path (default: nexo_chat.sqlite3)
ADMIN_IDS               Comma-separated Telegram user IDs
COMMUNITY_CHAT_ID       Telegram forum supergroup ID, usually -100...
TOPICS_JSON             JSON object of topic names to forum thread IDs,
e.g. {"general": 10, "books": 15}
COMMUNITY_INVITE_URL    Optional invite URL shown by /topics

The bot does not match people or relay private messages between users.
Users discuss topics directly in the configured community supergroup.
"""

import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional

from telegram import ChatPermissions, Update
from telegram.constants import ChatType
from telegram.ext import (
Application,
ApplicationBuilder,
CommandHandler,
ContextTypes,
MessageHandler,
filters,
)

logging.basicConfig(
format="%(asctime)s %(levelname)s %(name)s: %(message)s",
level=logging.INFO,
)
logger = logging.getLogger("nexo_chat")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "nexo_chat.sqlite3")
COMMUNITY_CHAT_ID = int(os.getenv("COMMUNITY_CHAT_ID", "0") or "0")
COMMUNITY_INVITE_URL = os.getenv("COMMUNITY_INVITE_URL", "").strip()

ADMIN_IDS = {
int(value.strip())
for value in os.getenv("ADMIN_IDS", "").split(",")
if value.strip().lstrip("-").isdigit()
}

try:
    raw_topics = json.loads(os.getenv("TOPICS_JSON", "{}"))
    if not isinstance(raw_topics, dict):
        raise ValueError("TOPICS_JSON must be a JSON object")
    TOPICS = {str(name): int(thread_id) for name, thread_id in raw_topics.items()}
except (json.JSONDecodeError, TypeError, ValueError) as exc:
    raise RuntimeError(f"Invalid TOPICS_JSON: {exc}") from exc

TEXT = {
    "en": {
raise RuntimeError(f"Invalid TOPICS_JSON: {exc}") from exc

TEXT = {
"en": {
"welcome": (
"Welcome to NEXO CHAT, a moderated friendship community. "
"There is no dating, romantic matching, or private messaging "
"between members. Use the community topics for group discussion.\n\n"
"Set up your optional profile with /setname and /setinterests. "
"Use /help to see commands."
),
"private_only": "Please use this command in a private chat with the bot.",
"saved": "Saved.",
"profile_empty": "Your profile is not set up yet. Use /setname and /setinterests.",

    raise RuntimeError(f"Invalid TOPICS_JSON: {exc}") from exc
try:
    raw_topics = json.loads(os.getenv("TOPICS_JSON", "{}"))
    if not isinstance(raw_topics, dict):
        raise ValueError("TOPICS_JSON must be a JSON object")
    TOPICS = {str(name): int(thread_id) for name, thread_id in raw_topics.items()}
except (json.JSONDecodeError, TypeError, ValueError) as exc:
    raise RuntimeError(f"Invalid TOPICS_JSON: {exc}") from exc
TEXT = {
    "en": {r profile\nName: {name}\nInterests: {interests}\nLanguage: {language}",
"topics": "Community topics:\n{topics}\n\nUse the community group to join a discussion.",
"no_topics": "No discussion topics are configured yet.",
"need_group": "This command is used in the configured community group.",
"reply_required": "Reply to a member's message to use this command.",
"cannot_self": "You cannot use this action on yourself.",
"blocked": "Block saved. The bot will remove direct reply interactions between you and that member where it can detect them.",
"unblocked": "Block removed.",
"reported": "Report sent to the moderators. Thank you.",
"report_admin": "New community report. Reporter ID: {reporter}; reported member ID: {target}; chat: {chat}; message: {message}. Please review in the group.",
"deleted": "Your profile and bot-held data have been deleted.",
"help": (
"Commands:\n"
"/profile — view your profile privately\n"
"/setname <name> — set your display name\n"
"/setinterests <item, item> — choose interests\n"
"/language en|uz|ru — choose your language\n"
"/topics — list community topics\n"
"/rules — read community rules\n"
"/report — reply to a message to report it\n"
"/block — reply to a message to block that member\n"
"/unblock — reply to a message to remove a block\n"
"/delete_me — delete your profile and bot-held data\n\n"
"No dating, romantic matching, or private member-to-member messaging."
),
"rules": (
"Community rules: be respectful; no harassment, threats, hate, "
"sexual content, spam, or sharing another person's private data. "
"Keep discussion in the relevant topic. Do not use this community "
"for dating or romantic matching. Report concerns to moderators."
),
"language_set": "Language set to English.",
"admin_only": "This command is only for configured moderators.",
"moderated": "Moderator action completed.",
"not_configured": "The community group is not configured.",
"bad_name": "Name must be between 1 and 40 characters.",
"bad_interests": "Provide up to 10 comma-separated interests, each up to 40 characters.",
"bad_language": "Choose a language: en, uz, or ru.",
"bad_duration": "Use /mute <minutes> as a reply (1–10080 minutes).",
"target_missing": "I couldn't identify the member from that reply.",
"group_only": "Use this command in the community group.",
},
"ru": {
"welcome": (
"Добро пожаловать в NEXO CHAT — модерируемое сообщество для дружеского общения. "
"Здесь нет знакомств для романтических отношений, подбора пар и личных сообщений "
"между участниками. Общайтесь в тематических групповых чатах.\n\n"
"Настройте профиль командами /setname и /setinterests. "
"Список команд: /help."
),
"private_only": "Используйте эту команду в личном чате с ботом.",
"saved": "Сохранено.",
"profile_empty": "Профиль ещё не заполнен. Используйте /setname и /setinterests.",
"profile": "Ваш профиль\nИмя: {name}\nИнтересы: {interests}\nЯзык: {language}",
"topics": "Темы сообщества:\n{topics}\n\nОткройте группу сообщества, чтобы участвовать.",
"no_topics": "Темы для обсуждения пока не настроены.",
"need_group": "Эта команда используется в настроенной группе сообщества.",
"reply_required": "Ответьте на сообщение участника, чтобы использовать эту команду.",
"cannot_self": "Нельзя применить это действие к себе.",
"blocked": "Блокировка сохранена. Бот будет удалять прямые ответы между вами и этим участником, когда сможет их определить.",
"unblocked": "Блокировка снята.",
"reported": "Жалоба отправлена модераторам. Спасибо.",
"report_admin": "Новая жалоба. ID автора: {reporter}; ID участника: {target}; чат: {chat}; сообщение: {message}. Проверьте группу.",
"deleted": "Ваш профиль и сохранённые ботом данные удалены.",
"help": (
"Команды:\n"
"/profile — посмотреть профиль в личном чате\n"
"/setname <имя> — задать отображаемое имя\n"
"/setinterests <тема, тема> — указать интересы\n"
"/language en|uz|ru — выбрать язык\n"
"/topics — список тем сообщества\n"
"/rules — правила сообщества\n"
"/report — ответьте на сообщение, чтобы пожаловаться\n"
"/block — ответьте на сообщение, чтобы заблокировать участника\n"
"/unblock — ответьте на сообщение, чтобы снять блокировку\n"
"/delete_me — удалить профиль и данные бота\n\n"
"Знакомства, подбор пар и личные сообщения между участниками запрещены."
),
"rules": (
"Правила: уважайте других; запрещены травля, угрозы, разжигание ненависти, "
"сексуальный контент, спам и публикация чужих личных данных. Пишите по теме "
"в соответствующем разделе. Сообщество не предназначено для знакомств "
"и романтического подбора. О нарушениях сообщайте модераторам."
),
"language_set": "Язык изменён на русский.",
"admin_only": "Команда доступна только назначенным модераторам.",
"moderated": "Действие модератора выполнено.",
"not_configured": "Группа сообщества не настроена.",
"bad_name": "Имя должно содержать от 1 до 40 символов.",
"bad_interests": "Укажите до 10 интересов через запятую, каждый не длиннее 40 символов.",
"bad_language": "Выберите язык: en, uz или ru.",
"bad_duration": "Ответьте командой /mute <минуты> (от 1 до 10080).",
"target_missing": "Не удалось определить участника по этому ответу.",
"group_only": "Используйте эту команду в группе сообщества.",
},
"uz": {
"welcome": (
"NEXO CHAT’ga xush kelibsiz — do‘stona suhbat uchun moderatsiya qilinadigan "
"hamjamiyat. Bu yerda romantik tanishuv, juftlik tanlash yoki a’zolar o‘rtasida "
"shaxsiy xabarlar yo‘q. Mavzuli guruh suhbatlaridan foydalaning.\n\n"
"Ixtiyoriy profilingizni /setname va /setinterests orqali sozlang. "
"Buyruqlar: /help."
),
"private_only": "Bu buyruqni bot bilan shaxsiy chatda ishlating.",
"saved": "Saqlandi.",
"profile_empty": "Profil hali sozlanmagan. /setname va /setinterests dan foydalaning.",
"profile": "Profilingiz\nIsm: {name}\nQiziqishlar: {interests}\nTil: {language}",
"topics": "Hamjamiyat mavzulari:\n{topics}\n\nSuhbatda qatnashish uchun hamjamiyat guruhini oching.",
"no_topics": "Hozircha muhokama mavzulari sozlanmagan.",
"need_group": "Bu buyruq sozlangan hamjamiyat guruhida ishlatiladi.",
"reply_required": "Bu buyruq uchun a’zoning xabariga javob bering.",
"cannot_self": "Bu amalni o‘zingizga qo‘llay olmaysiz.",
"blocked": "Blok saqlandi. Bot imkon bo‘lganda siz va shu a’zo o‘rtasidagi bevosita javoblarni o‘chiradi.",
"unblocked": "Blok olib tashlandi.",
"reported": "Shikoyat moderatorlarga yuborildi. Rahmat.",
"report_admin": "Yangi shikoyat. Yuboruvchi ID: {reporter}; a’zo ID: {target}; chat: {chat}; xabar: {message}. Guruhda tekshiring.",
"deleted": "Profilingiz va botda saqlangan ma’lumotlaringiz o‘chirildi.",
"help": (
"Buyruqlar:\n"
"/profile — profilni shaxsiy chatda ko‘rish\n"
"/setname <ism> — ko‘rinadigan ismni belgilash\n"
"/setinterests <mavzu, mavzu> — qiziqishlarni belgilash\n"
"/language en|uz|ru — tilni tanlash\n"
"/topics — hamjamiyat mavzulari\n"
"/rules — hamjamiyat qoidalari\n"
"/report — xabarga javob berib shikoyat qilish\n"
"/block — xabarga javob berib a’zoni bloklash\n"
"/unblock — xabarga javob berib blokni olib tashlash\n"
"/delete_me — profil va bot ma’lumotlarini o‘chirish\n\n"
"Romantik tanishuv, juftlik tanlash va a’zolar o‘rtasida shaxsiy xabarlar yo‘q."
),
"rules": (
"Qoidalar: hurmat bilan muomala qiling; tazyiq, tahdid, nafrat, jinsiy mazmun, "
"spam va boshqalarning shaxsiy ma’lumotlarini tarqatish taqiqlanadi. Tegishli "
"mavzuda yozing. Hamjamiyat tanishuv yoki romantik juftlik topish uchun emas. "
"Muammolar haqida moderatorlarga xabar bering."
),
"language_set": "Til o‘zbekchaga o‘zgartirildi.",
"admin_only": "Bu buyruq faqat tayinlangan moderatorlar uchun.",
"moderated": "Moderator amali bajarildi.",
"not_configured": "Hamjamiyat guruhi sozlanmagan.",
"bad_name": "Ism 1 dan 40 tagacha belgidan iborat bo‘lishi kerak.",
"bad_interests": "Vergul bilan ajratilgan 10 tagacha qiziqish kiriting; har biri 40 belgigacha.",
"bad_language": "Tilni tanlang: en, uz yoki ru.",
"bad_duration": "/mute <daqiqa> deb javob yozing (1–10080 daqiqa).",
"target_missing": "Javobdan a’zoni aniqlab bo‘lmadi.",
"group_only": "Bu buyruqni hamjamiyat guruhida ishlating.",
},
}

@contextmanager
def db():
connection = sqlite3.connect(DB_PATH, timeout=10)
connection.row_factory = sqlite3.Row
try:
connection.execute("PRAGMA foreign_keys = ON")
yield connection
connection.commit()
finally:
connection.close()

def init_db() -> None:
with db() as conn:
conn.execute("PRAGMA journal_mode = WAL")
conn.executescript(
"""
CREATE TABLE IF NOT EXISTS users (
user_id INTEGER PRIMARY KEY,
language TEXT NOT NULL DEFAULT 'en',
display_name TEXT NOT NULL DEFAULT '',
interests TEXT NOT NULL DEFAULT '',
created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS blocks (  
            blocker_id INTEGER NOT NULL,  
            blocked_id INTEGER NOT NULL,  
            created_at TEXT NOT NULL,  
            PRIMARY KEY (blocker_id, blocked_id)  
        );  

        CREATE TABLE IF NOT EXISTS reports (  
            id INTEGER PRIMARY KEY AUTOINCREMENT,  
            reporter_id INTEGER NOT NULL,  
            target_id INTEGER NOT NULL,  
            chat_id INTEGER NOT NULL,  
            message_id INTEGER NOT NULL,  
            created_at TEXT NOT NULL  
        );  

        CREATE TABLE IF NOT EXISTS warnings (  
            id INTEGER PRIMARY KEY AUTOINCREMENT,  
            user_id INTEGER NOT NULL,  
            admin_id INTEGER NOT NULL,  
            reason TEXT NOT NULL DEFAULT '',  
            created_at TEXT NOT NULL  
        );  
        """  
    )

def now_iso() -> str:
return datetime.now(timezone.utc).isoformat()

def get_language(user_id: int) -> str:
with db() as conn:
row = conn.execute(
"SELECT language FROM users WHERE user_id = ?", (user_id,)
).fetchone()
return row["language"] if row else "en"

def tr(user_id: int, key: str, **kwargs) -> str:
language = get_language(user_id)
return TEXT.get(language, TEXT["en"])[key].format(**kwargs)

def ensure_user(user_id: int) -> None:
with db() as conn:
conn.execute(
"INSERT OR IGNORE INTO users (user_id, created_at) VALUES (?, ?)",
(user_id, now_iso()),
)

def is_admin(user_id: int) -> bool:
return user_id in ADMIN_IDS

def is_community_group(chat_id: int) -> bool:
return bool(COMMUNITY_CHAT_ID) and chat_id == COMMUNITY_CHAT_ID

def replied_user(update: Update) -> Optional[int]:
message = update.effective_message
reply = message.reply_to_message if message else None
if not reply or not reply.from_user or reply.from_user.is_bot:
return None
return reply.from_user.id

async def private_only(update: Update) -> bool:
message = update.effective_message
return bool(message and message.chat.type == ChatType.PRIVATE)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
ensure_user(user.id)
await message.reply_text(tr(user.id, "welcome"))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if user and message:
await message.reply_text(tr(user.id, "help"))

async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if user and message:
await message.reply_text(tr(user.id, "rules"))

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if message.chat.type != ChatType.PRIVATE:
await message.reply_text(tr(user.id, "private_only"))
return

with db() as conn:  
    row = conn.execute(  
        "SELECT display_name, interests, language FROM users WHERE user_id = ?",  
        (user.id,),  
    ).fetchone()  

if not row:  
    await message.reply_text(tr(user.id, "profile_empty"))  
    return  

await message.reply_text(  
    tr(  
        user.id,  
        "profile",  
        name=row["display_name"] or "—",  
        interests=row["interests"] or "—",  
        language=row["language"],  
    )  
)

async def setname_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if message.chat.type != ChatType.PRIVATE:
await message.reply_text(tr(user.id, "private_only"))
return

name = " ".join(context.args).strip()  
if not 1 <= len(name) <= 40:  
    await message.reply_text(tr(user.id, "bad_name"))  
    return  

ensure_user(user.id)  
with db() as conn:  
    conn.execute("UPDATE users SET display_name = ? WHERE user_id = ?", (name, user.id))  
await message.reply_text(tr(user.id, "saved"))

async def setinterests_command(
update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if message.chat.type != ChatType.PRIVATE:
await message.reply_text(tr(user.id, "private_only"))
return

raw = " ".join(context.args)  
interests = [item.strip() for item in raw.split(",") if item.strip()]  
if len(interests) > 10 or any(len(item) > 40 for item in interests):  
    await message.reply_text(tr(user.id, "bad_interests"))  
    return  

ensure_user(user.id)  
with db() as conn:  
    conn.execute(  
        "UPDATE users SET interests = ? WHERE user_id = ?",  
        (", ".join(interests), user.id),  
    )  
await message.reply_text(tr(user.id, "saved"))

async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if message.chat.type != ChatType.PRIVATE:
await message.reply_text(tr(user.id, "private_only"))
return

language = context.args[0].lower() if context.args else ""  
if language not in TEXT:  
    await message.reply_text(tr(user.id, "bad_language"))  
    return  

ensure_user(user.id)  
with db() as conn:  
    conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, user.id))  
await message.reply_text(tr(user.id, "language_set"))

async def topics_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if not TOPICS:
await message.reply_text(tr(user.id, "no_topics"))
return

names = "\n".join(f"• {name}" for name in sorted(TOPICS))  
result = tr(user.id, "topics", topics=names)  
if COMMUNITY_INVITE_URL:  
    result += f"\n\n{COMMUNITY_INVITE_URL}"  
await message.reply_text(result)

async def delete_me_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if message.chat.type != ChatType.PRIVATE:
await message.reply_text(tr(user.id, "private_only"))
return

with db() as conn:  
    conn.execute("DELETE FROM users WHERE user_id = ?", (user.id,))  
    conn.execute(  
        "DELETE FROM blocks WHERE blocker_id = ? OR blocked_id = ?",  
        (user.id, user.id),  
    )  
    conn.execute(  
        "DELETE FROM reports WHERE reporter_id = ? OR target_id = ?",  
        (user.id, user.id),  
    )  
    conn.execute("DELETE FROM warnings WHERE user_id = ?", (user.id,))  
await message.reply_text(tr(user.id, "deleted"))

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if not is_community_group(message.chat_id):
await message.reply_text(tr(user.id, "need_group"))
return

target_id = replied_user(update)  
if target_id is None:  
    await message.reply_text(tr(user.id, "reply_required"))  
    return  
if target_id == user.id:  
    await message.reply_text(tr(user.id, "cannot_self"))  
    return  

source_message = message.reply_to_message  
with db() as conn:  
    conn.execute(  
        """  
        INSERT INTO reports (reporter_id, target_id, chat_id, message_id, created_at)  
        VALUES (?, ?, ?, ?, ?)  
        """,  
        (user.id, target_id, message.chat_id, source_message.message_id, now_iso()),  
    )  

for admin_id in ADMIN_IDS:  
    try:  
        await context.bot.send_message(  
            chat_id=admin_id,  
            text=tr(  
                user.id,  
                "report_admin",  
                reporter=user.id,  
                target=target_id,  
                chat=message.chat_id,  
                message=source_message.message_id,  
            ),  
        )  
    except Exception:  
        logger.info("Could not notify moderator %s about a report", admin_id)  

await message.reply_text(tr(user.id, "reported"))

async def block_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
if not is_community_group(message.chat_id):
await message.reply_text(tr(user.id, "need_group"))
return

target_id = replied_user(update)  
if target_id is None:  
    await message.reply_text(tr(user.id, "reply_required"))  
    return  
if target_id == user.id:  
    await message.reply_text(tr(user.id, "cannot_self"))  
    return  

with db() as conn:  
    conn.execute(  
        "INSERT OR IGNORE INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?)",  
        (user.id, target_id, now_iso()),  
    )  
await message.reply_text(tr(user.id, "blocked"))

async def unblock_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
user = update.effective_user
message = update.effective_message
if not user or not message:
return
target_id = replied_user(update)
if target_id is None:
await message.reply_text(tr(user.id, "reply_required"))
return

with db() as conn:  
    conn.execute(  
        "DELETE FROM blocks WHERE blocker_id = ? AND blocked_id = ?",  
        (user.id, target_id),  
    )  
await message.reply_text(tr(user.id, "unblocked"))

async def block_interaction_guard(
update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
"""Remove replies between a pair when either member has blocked the other."""
message = update.effective_message
sender = update.effective_user
if not message or not sender or sender.is_bot or not is_community_group(message.chat_id):
return

reply = message.reply_to_message  
if not reply or not reply.from_user or reply.from_user.is_bot:  
    return  

other_id = reply.from_user.id  
if other_id == sender.id:  
    return  

with db() as conn:  
    row = conn.execute(  
        """  
        SELECT 1 FROM blocks  
        WHERE (blocker_id = ? AND blocked_id = ?)  
           OR (blocker_id = ? AND blocked_id = ?)  
        LIMIT 1  
        """,  
        (sender.id, other_id, other_id, sender.id),  
    ).fetchone()  

if row:  
    try:  
        await message.delete()  
    except Exception:  
        logger.info("Could not remove blocked reply in chat %s", message.chat_id)

async def admin_target(
update: Update, context: ContextTypes.DEFAULT_TYPE
) -> tuple[Optional[int], Optional[object], Optional[object]]:
user = update.effective_user
message = update.effective_message
if not user or not message:
return None, user, message
if not is_admin(user.id):
await message.reply_text(tr(user.id, "admin_only"))
return None, user, message
if not is_community_group(message.chat_id):
await message.reply_text(tr(user.id, "need_group"))
return None, user, message

target_id = replied_user(update)  
if target_id is None:  
    await message.reply_text(tr(user.id, "reply_required"))  
    return None, user, message  
if target_id == user.id:  
    await message.reply_text(tr(user.id, "cannot_self"))  
    return None, user, message  
return target_id, user, message

async def warn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
target_id, admin, message = await admin_target(update, context)
if target_id is None or not admin or not message:
return
reason = " ".join(context.args).strip()[:300]
with db() as conn:
conn.execute(
"INSERT INTO warnings (user_id, admin_id, reason, created_at) VALUES (?, ?, ?, ?)",
(target_id, admin.id, reason, now_iso()),
)
await message.reply_text(tr(admin.id, "moderated"))

async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
target_id, admin, message = await admin_target(update, context)
if target_id is None or not admin or not message:
return
try:
minutes = int(context.args[0])
if not 1 <= minutes <= 10080:
raise ValueError
except (IndexError, ValueError):
await message.reply_text(tr(admin.id, "bad_duration"))
return

until = datetime.now(timezone.utc) + timedelta(minutes=minutes)  
try:  
    await context.bot.restrict_chat_member(  
        chat_id=message.chat_id,  
        user_id=target_id,  
        permissions=ChatPermissions(can_send_messages=False),  
        until_date=until,  
    )  
    await message.reply_text(tr(admin.id, "moderated"))  
except Exception:  
    logger.exception("Mute failed")  
    await message.reply_text(tr(admin.id, "moderated"))

async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
target_id, admin, message = await admin_target(update, context)
if target_id is None or not admin or not message:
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
await message.reply_text(tr(admin.id, "moderated"))
except Exception:
logger.exception("Unmute failed")
await message.reply_text(tr(admin.id, "moderated"))

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
target_id, admin, message = await admin_target(update, context)
if target_id is None or not admin or not message:
return
try:
await context.bot.ban_chat_member(chat_id=message.chat_id, user_id=target_id)
await message.reply_text(tr(admin.id, "moderated"))
except Exception:
logger.exception("Ban failed")
await message.reply_text(tr(admin.id, "moderated"))

async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
target_id, admin, message = await admin_target(update, context)
if target_id is None or not admin or not message:
return
try:
await context.bot.unban_chat_member(
chat_id=message.chat_id, user_id=target_id, only_if_banned=True
)
await message.reply_text(tr(admin.id, "moderated"))
except Exception:
logger.exception("Unban failed")
await message.reply_text(tr(admin.id, "moderated"))

async def post_init(application: Application) -> None:
init_db()
if not COMMUNITY_CHAT_ID:
logger.warning("COMMUNITY_CHAT_ID is not set; community commands will be limited.")
if not TOPICS:
logger.warning("TOPICS_JSON is empty; no topic list will be shown.")

def main() -> None:
if not BOT_TOKEN:
raise RuntimeError("Set BOT_TOKEN in the environment; do not hard-code it.")

application = (  
    ApplicationBuilder()  
    .token(BOT_TOKEN)  
    .post_init(post_init)  
    .build()  
)  

application.add_handler(CommandHandler("start", start))  
application.add_handler(CommandHandler("help", help_command))  
application.add_handler(CommandHandler("rules", rules_command))  
application.add_handler(CommandHandler("profile", profile_command))  
application.add_handler(CommandHandler("setname", setname_command))  
application.add_handler(CommandHandler("setinterests", setinterests_command))  
application.add_handler(CommandHandler("language", language_command))  
application.add_handler(CommandHandler("topics", topics_command))  
application.add_handler(CommandHandler("delete_me", delete_me_command))  

application.add_handler(CommandHandler("report", report_command))  
application.add_handler(CommandHandler("block", block_command))  
application.add_handler(CommandHandler("unblock", unblock_command))  

application.add_handler(CommandHandler("warn", warn_command))  
application.add_handler(CommandHandler("mute", mute_command))  
application.add_handler(CommandHandler("unmute", unmute_command))  
application.add_handler(CommandHandler("ban", ban_command))  
application.add_handler(CommandHandler("unban", unban_command))  

# Blocks detectable reply interactions in the configured community group.  
application.add_handler(  
    MessageHandler(filters.ALL & ~filters.COMMAND, block_interaction_guard)  
)  

application.run_polling(allowed_updates=Update.ALL_TYPES)

if name == "main":
main()
