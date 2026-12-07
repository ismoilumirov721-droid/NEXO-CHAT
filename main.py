import os
import sqlite3
from datetime import datetime, timezone

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
Application,
CallbackQueryHandler,
CommandHandler,
ContextTypes,
MessageHandler,
filters,
)

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DB_PATH = os.getenv("DATABASE_PATH", "nexo_chat.sqlite3")

TEXT = {
"en": {
"choose_language": "Choose your language:",
"welcome": "Welcome to NEXO CHAT! Meet people in your city.",
"menu": "What would you like to do?",
"profile": "My profile",
"edit_profile": "Create / edit profile",
"discover": "Discover people",
"matches": "My matches",
"language": "Language",
"ask_name": "What should we call you?",
"ask_age": "How old are you? Enter a number from 18 to 120.",
"bad_age": "Please enter a valid age from 18 to 120.",
"ask_city": "Choose your city:",
"ask_bio": "Write a short bio (up to 300 characters).",
"bad_bio": "Please keep your bio to 300 characters or fewer.",
"ask_photo": "Send a profile photo, or type /skip to continue without one.",
"photo_needed": "Please send a photo, or type /skip.",
"profile_saved": "Your profile is ready!",
"incomplete": "Please create a profile first.",
"no_people": "No new profiles to show right now. Try again later.",
"like": "Like",
"pass": "Pass",
"liked": "Like saved.",
"passed": "Passed.",
"matched": "It's a mutual match! Chat stays closed until you both choose to start it.",
"consent_question": "Do you want to open a private chat with this person?",
"yes_chat": "Yes, start chat",
"no_chat": "Not now",
"consent_saved": "Your choice is saved. The chat opens only if you both agree.",
"chat_ready": "You both agreed. You can now message each other here. Use /stopchat to end the chat.",
"chat_not_open": "There is no mutually approved chat open. Visit My matches to request one.",
"chat_ended": "Chat ended for you. You can reopen it from My matches if you both agree.",
"no_matches": "You don't have any matches yet.",
"match_with": "Match with {name}",
"chat": "Chat",
"block": "Block",
"report": "Report",
"blocked": "User blocked. You won't see each other or receive messages from them.",
"reported": "Report received. Thank you for helping keep NEXO CHAT safe.",
"language_saved": "Language updated.",
"help": "Use the menu to create a profile, discover people, and view matches. Chats open only after both people accept.",
"unknown": "Use the menu to continue.",
},
"ru": {
"choose_language": "Выберите язык:",
"welcome": "Добро пожаловать в NEXO CHAT! Знакомьтесь с людьми в своём городе.",
"menu": "Что хотите сделать?",
"profile": "Мой профиль",
"edit_profile": "Создать / изменить профиль",
"discover": "Найти людей",
"matches": "Мои совпадения",
"language": "Язык",
"ask_name": "Как вас называть?",
"ask_age": "Сколько вам лет? Введите число от 18 до 120.",
"bad_age": "Введите корректный возраст от 18 до 120.",
"ask_city": "Выберите город:",
"ask_bio": "Напишите короткое описание (до 300 символов).",
"bad_bio": "Описание должно быть не длиннее 300 символов.",
"ask_photo": "Отправьте фото профиля или введите /skip, чтобы продолжить без фото.",
"photo_needed": "Отправьте фото или введите /skip.",
"profile_saved": "Профиль готов!",
"incomplete": "Сначала создайте профиль.",
"no_people": "Новых профилей пока нет. Попробуйте позже.",
"like": "Нравится",
"pass": "Пропустить",
"liked": "Отметка «Нравится» сохранена.",
"passed": "Профиль пропущен.",
"matched": "У вас взаимная симпатия! Чат откроется, только если вы оба согласитесь.",
"consent_question": "Хотите открыть личный чат с этим человеком?",
"yes_chat": "Да, начать чат",
"no_chat": "Не сейчас",
"consent_saved": "Ваш выбор сохранён. Чат откроется, только если вы оба согласитесь.",
"chat_ready": "Вы оба согласились. Теперь можете переписываться здесь. Чтобы завершить чат, используйте /stopchat.",
"chat_not_open": "Нет чата, одобренного вами обоими. Запросите его в разделе «Мои совпадения».",
"chat_ended": "Чат остановлен для вас. Его можно открыть снова в «Моих совпадениях», если вы оба согласитесь.",
"no_matches": "Совпадений пока нет.",
"match_with": "Совпадение с {name}",
"chat": "Чат",
"block": "Заблокировать",
"report": "Пожаловаться",
"blocked": "Пользователь заблокирован. Вы не будете видеть друг друга и получать от него сообщения.",
"reported": "Жалоба отправлена. Спасибо, что помогаете поддерживать безопасность NEXO CHAT.",
"language_saved": "Язык обновлён.",
"help": "Используйте меню, чтобы создать профиль, найти людей и посмотреть совпадения. Чат откроется, только если оба человека согласятся.",
"unknown": "Продолжите с помощью меню.",
},
"uz": {
"choose_language": "Tilni tanlang:",
"welcome": "NEXO CHAT'ga xush kelibsiz! Shaharingizdagi insonlar bilan tanishing.",
"menu": "Nima qilmoqchisiz?",
"profile": "Profilim",
"edit_profile": "Profil yaratish / tahrirlash",
"discover": "Insonlarni topish",
"matches": "Mosliklarim",
"language": "Til",
"ask_name": "Sizni qanday chaqirishsin?",
"ask_age": "Yoshingiz nechida? 18 dan 120 gacha son kiriting.",
"bad_age": "18 dan 120 gacha bo‘lgan yoshni kiriting.",
"ask_city": "Shahringizni tanlang:",
"ask_bio": "Qisqacha o‘zingiz haqingizda yozing (300 belgigacha).",
"bad_bio": "Matn 300 belgidan oshmasligi kerak.",
"ask_photo": "Profil rasmini yuboring yoki rasmsiz davom etish uchun /skip yozing.",
"photo_needed": "Rasm yuboring yoki /skip yozing.",
"profile_saved": "Profilingiz tayyor!",
"incomplete": "Avval profil yarating.",
"no_people": "Hozircha yangi profil yo‘q. Keyinroq urinib ko‘ring.",
"like": "Yoqdi",
"pass": "O‘tkazish",
"liked": "Yoqtirish saqlandi.",
"passed": "Profil o‘tkazildi.",
"matched": "Siz o‘zaro yoqdingiz! Suhbat faqat ikkalangiz rozilik berganingizdan keyin ochiladi.",
"consent_question": "Bu inson bilan shaxsiy suhbatni boshlaysizmi?",
"yes_chat": "Ha, suhbatni boshlash",
"no_chat": "Hozir emas",
"consent_saved": "Tanlovingiz saqlandi. Suhbat faqat ikkalangiz rozi bo‘lsangiz ochiladi.",
"chat_ready": "Ikkalangiz ham rozilik berdingiz. Endi shu yerda yozishishingiz mumkin. Suhbatni tugatish uchun /stopchat yozing.",
"chat_not_open": "Ikkalangiz rozilik bergan suhbat yo‘q. So‘rov yuborish uchun «Mosliklarim» bo‘limiga kiring.",
"chat_ended": "Suhbat siz uchun to‘xtatildi. Ikkalangiz rozi bo‘lsangiz, «Mosliklarim» orqali qayta ochishingiz mumkin.",
"no_matches": "Hozircha mosliklar yo‘q.",
"match_with": "{name} bilan moslik",
"chat": "Suhbat",
"block": "Bloklash",
"report": "Shikoyat",
"blocked": "Foydalanuvchi bloklandi. Bir-biringizni ko‘rmaysiz va undan xabar olmaysiz.",
"reported": "Shikoyat qabul qilindi. NEXO CHAT xavfsizligiga yordam berganingiz uchun rahmat.",
"language_saved": "Til yangilandi.",
"help": "Profil yarating, insonlarni toping va mosliklaringizni ko‘ring. Suhbat faqat ikkala inson rozilik berganidan keyin ochiladi.",
"unknown": "Davom etish uchun menyudan foydalaning.",
},
}

CITIES = {
"Tashkent": {"en": "Tashkent", "ru": "Ташкент", "uz": "Toshkent"},
"Samarkand": {"en": "Samarkand", "ru": "Самарканд", "uz": "Samarqand"},
"Bukhara": {"en": "Bukhara", "ru": "Бухара", "uz": "Buxoro"},
"Andijan": {"en": "Andijan", "ru": "Андижан", "uz": "Andijon"},
"Fergana": {"en": "Fergana", "ru": "Фергана", "uz": "Farg‘ona"},
"Nukus": {"en": "Nukus", "ru": "Нукус", "uz": "Nukus"},
"Other": {"en": "Other", "ru": "Другой", "uz": "Boshqa"},
}

def db():
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
return conn

def init_db():
with db() as conn:
conn.executescript(
"""
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS users (  
            user_id INTEGER PRIMARY KEY,  
            language TEXT,  
            name TEXT,  
            age INTEGER,  
            city TEXT,  
            bio TEXT,  
            photo_file_id TEXT,  
            setup_step TEXT  
        );  

        CREATE TABLE IF NOT EXISTS swipes (  
            from_id INTEGER NOT NULL,  
            to_id INTEGER NOT NULL,  
            action TEXT NOT NULL,  
            PRIMARY KEY (from_id, to_id)  
        );  

        CREATE TABLE IF NOT EXISTS likes (  
            from_id INTEGER NOT NULL,  
            to_id INTEGER NOT NULL,  
            PRIMARY KEY (from_id, to_id)  
        );  

        CREATE TABLE IF NOT EXISTS matches (  
            user1 INTEGER NOT NULL,  
            user2 INTEGER NOT NULL,  
            consent1 INTEGER NOT NULL DEFAULT 0,  
            consent2 INTEGER NOT NULL DEFAULT 0,  
            active INTEGER NOT NULL DEFAULT 0,  
            PRIMARY KEY (user1, user2)  
        );  

        CREATE TABLE IF NOT EXISTS blocks (  
            blocker_id INTEGER NOT NULL,  
            blocked_id INTEGER NOT NULL,  
            PRIMARY KEY (blocker_id, blocked_id)  
        );  

        CREATE TABLE IF NOT EXISTS reports (  
            id INTEGER PRIMARY KEY AUTOINCREMENT,  
            reporter_id INTEGER NOT NULL,  
            reported_id INTEGER NOT NULL,  
            created_at TEXT NOT NULL  
        );  
        """  
    )

def t(user_id, key, **kwargs):
with db() as conn:
row = conn.execute(
"SELECT language FROM users WHERE user_id = ?", (user_id,)
).fetchone()
language = row["language"] if row and row["language"] in TEXT else "en"
return TEXT[language][key].format(**kwargs)

def lang_keyboard():
return InlineKeyboardMarkup(
[[
InlineKeyboardButton("O‘zbekcha", callback_data="lang:uz"),
InlineKeyboardButton("Русский", callback_data="lang:ru"),
InlineKeyboardButton("English", callback_data="lang:en"),
]]
)

def main_menu_keyboard(user_id):
return InlineKeyboardMarkup([
[InlineKeyboardButton(t(user_id, "edit_profile"), callback_data="profile:edit")],
[InlineKeyboardButton(t(user_id, "profile"), callback_data="profile:view")],
[InlineKeyboardButton(t(user_id, "discover"), callback_data="discover")],
[InlineKeyboardButton(t(user_id, "matches"), callback_data="matches")],
[InlineKeyboardButton(t(user_id, "language"), callback_data="language")],
])

async def show_menu(chat_id, user_id, context, welcome=False):
message = t(user_id, "welcome") + "\n\n" + t(user_id, "menu") if welcome else t(user_id, "menu")
await context.bot.send_message(
chat_id=chat_id, text=message, reply_markup=main_menu_keyboard(user_id)
)

async def start_profile(chat_id, user_id, context):
with db() as conn:
conn.execute("UPDATE users SET setup_step = 'name' WHERE user_id = ?", (user_id,))
await context.bot.send_message(chat_id, t(user_id, "ask_name"))

def profile_text(row, language):
city = CITIES.get(row["city"], {}).get(language, row["city"] or "")
bio = row["bio"] or ""
return f'{row["name"]}, {row["age"]}\n{city}\n\n{bio}'

async def show_profile(chat_id, user_id, context):
with db() as conn:
row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
if not row or not row["name"]:
await context.bot.send_message(chat_id, t(user_id, "incomplete"))
return
language = row["language"] or "en"
caption = profile_text(row, language)
if row["photo_file_id"]:
await context.bot.send_photo(chat_id, row["photo_file_id"], caption=caption)
else:
await context.bot.send_message(chat_id, caption)

def pair_ids(a, b):
return (min(a, b), max(a, b))

async def show_discovery(chat_id, user_id, context):
with db() as conn:
me = conn.execute("SELECT name FROM users WHERE user_id = ?", (user_id,)).fetchone()
if not me or not me["name"]:
await context.bot.send_message(chat_id, t(user_id, "incomplete"))
return

candidates = conn.execute(  
        """  
        SELECT u.* FROM users u  
        WHERE u.user_id != ? AND u.name IS NOT NULL  
          AND NOT EXISTS (  
            SELECT 1 FROM swipes s WHERE s.from_id = ? AND s.to_id = u.user_id  
          )  
          AND NOT EXISTS (  
            SELECT 1 FROM blocks b  
            WHERE (b.blocker_id = ? AND b.blocked_id = u.user_id)  
               OR (b.blocker_id = u.user_id AND b.blocked_id = ?)  
          )  
          AND NOT EXISTS (  
            SELECT 1 FROM matches m  
            WHERE m.user1 = MIN(?, u.user_id) AND m.user2 = MAX(?, u.user_id)  
          )  
        ORDER BY RANDOM()  
        LIMIT 1  
        """,  
        (user_id, user_id, user_id, user_id, user_id, user_id),  
    ).fetchone()  

if not candidates:  
    await context.bot.send_message(chat_id, t(user_id, "no_people"))  
    return  

with db() as conn:  
    me_row = conn.execute("SELECT language FROM users WHERE user_id = ?", (user_id,)).fetchone()  
language = me_row["language"] if me_row and me_row["language"] in TEXT else "en"  
caption = profile_text(candidates, language)  
keyboard = InlineKeyboardMarkup([[  
    InlineKeyboardButton(t(user_id, "like"), callback_data=f"swipe:like:{candidates['user_id']}"),  
    InlineKeyboardButton(t(user_id, "pass"), callback_data=f"swipe:pass:{candidates['user_id']}"),  
]])  
if candidates["photo_file_id"]:  
    await context.bot.send_photo(chat_id, candidates["photo_file_id"], caption=caption, reply_markup=keyboard)  
else:  
    await context.bot.send_message(chat_id, caption, reply_markup=keyboard)

async def show_matches(chat_id, user_id, context):
with db() as conn:
rows = conn.execute(
"""
SELECT m.*, CASE WHEN m.user1 = ? THEN m.user2 ELSE m.user1 END AS other_id,
u.name, u.age, u.city
FROM matches m
JOIN users u ON u.user_id = CASE WHEN m.user1 = ? THEN m.user2 ELSE m.user1 END
WHERE m.user1 = ? OR m.user2 = ?
ORDER BY u.name
""",
(user_id, user_id, user_id, user_id),
).fetchall()

if not rows:  
    await context.bot.send_message(chat_id, t(user_id, "no_matches"))  
    return  

for row in rows:  
    label = t(user_id, "match_with", name=row["name"])  
    keyboard = InlineKeyboardMarkup([[  
        InlineKeyboardButton(t(user_id, "chat"), callback_data=f"chat:{row['other_id']}"),  
        InlineKeyboardButton(t(user_id, "block"), callback_data=f"block:{row['other_id']}"),  
        InlineKeyboardButton(t(user_id, "report"), callback_data=f"report:{row['other_id']}"),  
    ]])  
    await context.bot.send_message(chat_id, label, reply_markup=keyboard)

async def ask_chat_consent(chat_id, user_id, other_id, context):
with db() as conn:
a, b = pair_ids(user_id, other_id)
match = conn.execute(
"SELECT * FROM matches WHERE user1 = ? AND user2 = ?", (a, b)
).fetchone()
if not match:
await context.bot.send_message(chat_id, t(user_id, "no_matches"))
return
keyboard = InlineKeyboardMarkup([[
InlineKeyboardButton(t(user_id, "yes_chat"), callback_data=f"consent:yes:{other_id}"),
InlineKeyboardButton(t(user_id, "no_chat"), callback_data=f"consent:no:{other_id}"),
]])
await context.bot.send_message(chat_id, t(user_id, "consent_question"), reply_markup=keyboard)

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
query = update.callback_query
await query.answer()
user_id = query.from_user.id
data = query.data or ""

with db() as conn:  
    conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))  

if data.startswith("lang:"):  
    language = data.split(":", 1)[1]  
    if language not in TEXT:  
        return  
    with db() as conn:  
        conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, user_id))  
    await query.message.reply_text(t(user_id, "language_saved"))  
    await show_menu(query.message.chat_id, user_id, context, welcome=True)  
    return  

if data == "language":  
    await query.message.reply_text(t(user_id, "choose_language"), reply_markup=lang_keyboard())  
    return  

if data == "profile:edit":  
    await start_profile(query.message.chat_id, user_id, context)  
    return  

if data == "profile:view":  
    await show_profile(query.message.chat_id, user_id, context)  
    return  

if data == "discover":  
    await show_discovery(query.message.chat_id, user_id, context)  
    return  

if data == "matches":  
    await show_matches(query.message.chat_id, user_id, context)  
    return  

if data.startswith("swipe:"):  
    _, action, target = data.split(":")  
    target_id = int(target)  
    if action == "pass":  
        with db() as conn:  
            conn.execute(  
                "INSERT OR REPLACE INTO swipes (from_id, to_id, action) VALUES (?, ?, 'pass')",  
                (user_id, target_id),  
            )  
        await query.message.reply_text(t(user_id, "passed"))  
        await show_discovery(query.message.chat_id, user_id, context)  
        return  

    with db() as conn:  
        conn.execute(  
            "INSERT OR REPLACE INTO swipes (from_id, to_id, action) VALUES (?, ?, 'like')",  
            (user_id, target_id),  
        )  
        conn.execute("INSERT OR IGNORE INTO likes (from_id, to_id) VALUES (?, ?)", (user_id, target_id))  
        reciprocal = conn.execute(  
            "SELECT 1 FROM likes WHERE from_id = ? AND to_id = ?", (target_id, user_id)  
        ).fetchone()  

    if reciprocal:  
        a, b = pair_ids(user_id, target_id)  
        with db() as conn:  
            conn.execute(  
                "INSERT OR IGNORE INTO matches (user1, user2) VALUES (?, ?)", (a, b)  
            )  
        for person_id in (user_id, target_id):  
            keyboard = InlineKeyboardMarkup([[  
                InlineKeyboardButton(t(person_id, "yes_chat"), callback_data=f"consent:yes:{target_id if person_id == user_id else user_id}"),  
                InlineKeyboardButton(t(person_id, "no_chat"), callback_data=f"consent:no:{target_id if person_id == user_id else user_id}"),  
            ]])  
            await context.bot.send_message(person_id, t(person_id, "matched"), reply_markup=keyboard)  
    else:  
        await query.message.reply_text(t(user_id, "liked"))  
    await show_discovery(query.message.chat_id, user_id, context)  
    return  

if data.startswith("consent:"):  
    _, answer, target = data.split(":")  
    target_id = int(target)  
    a, b = pair_ids(user_id, target_id)  
    with db() as conn:  
        match = conn.execute(  
            "SELECT * FROM matches WHERE user1 = ? AND user2 = ?", (a, b)  
        ).fetchone()  
        if not match:  
            await query.message.reply_text(t(user_id, "no_matches"))  
            return  
        consent_column = "consent1" if user_id == a else "consent2"  
        value = 1 if answer == "yes" else 0  
        conn.execute(  
            f"UPDATE matches SET {consent_column} = ? WHERE user1 = ? AND user2 = ?",  
            (value, a, b),  
        )  
        updated = conn.execute(  
            "SELECT * FROM matches WHERE user1 = ? AND user2 = ?", (a, b)  
        ).fetchone()  
        active = int(bool(updated["consent1"] and updated["consent2"]))  
        conn.execute(  
            "UPDATE matches SET active = ? WHERE user1 = ? AND user2 = ?",  
            (active, a, b),  
        )  
    if active:  
        for person_id in (a, b):  
            await context.bot.send_message(person_id, t(person_id, "chat_ready"))  
    else:  
        await query.message.reply_text(t(user_id, "consent_saved"))  
    return  

if data.startswith("block:"):  
    target_id = int(data.split(":")[1])  
    with db() as conn:  
        conn.execute(  
            "INSERT OR IGNORE INTO blocks (blocker_id, blocked_id) VALUES (?, ?)",  
            (user_id, target_id),  
        )  
        a, b = pair_ids(user_id, target_id)  
        conn.execute("DELETE FROM matches WHERE user1 = ? AND user2 = ?", (a, b))  
    await query.message.reply_text(t(user_id, "blocked"))  
    return  

if data.startswith("report:"):  
    target_id = int(data.split(":")[1])  
    with db() as conn:  
        conn.execute(  
            "INSERT INTO reports (reporter_id, reported_id, created_at) VALUES (?, ?, ?)",  
            (user_id, target_id, datetime.now(timezone.utc).isoformat()),  
        )  
    await query.message.reply_text(t(user_id, "reported"))

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id = update.effective_user.id
with db() as conn:
conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
row = conn.execute("SELECT language FROM users WHERE user_id = ?", (user_id,)).fetchone()
if not row or not row["language"]:
await update.message.reply_text(t(user_id, "choose_language"), reply_markup=lang_keyboard())
else:
await show_menu(update.effective_chat.id, user_id, context, welcome=True)

async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
await show_menu(update.effective_chat.id, update.effective_user.id, context)

async def matches_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
await show_matches(update.effective_chat.id, update.effective_user.id, context)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(t(update.effective_user.id, "help"))

async def skip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id = update.effective_user.id
with db() as conn:
row = conn.execute("SELECT setup_step FROM users WHERE user_id = ?", (user_id,)).fetchone()
if not row or row["setup_step"] != "photo":
await update.message.reply_text(t(user_id, "unknown"))
return
conn.execute("UPDATE users SET setup_step = NULL WHERE user_id = ?", (user_id,))
await update.message.reply_text(t(user_id, "profile_saved"))
await show_menu(update.effective_chat.id, user_id, context)

async def stopchat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id = update.effective_user.id
with db() as conn:
rows = conn.execute(
"SELECT user1, user2 FROM matches WHERE active = 1 AND (user1 = ? OR user2 = ?)",
(user_id, user_id),
).fetchall()
conn.execute(
"UPDATE matches SET active = 0 WHERE user1 = ? OR user2 = ?",
(user_id, user_id),
)
for row in rows:
other_id = row["user2"] if row["user1"] == user_id else row["user1"]
await context.bot.send_message(other_id, t(other_id, "chat_ended"))
await update.message.reply_text(t(user_id, "chat_ended"))

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
message = update.effective_message
user_id = update.effective_user.id

with db() as conn:  
    conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))  
    row = conn.execute(  
        "SELECT setup_step FROM users WHERE user_id = ?", (user_id,)  
    ).fetchone()  
    step = row["setup_step"] if row else None  

if step == "name":  
    if not message.text:  
        await message.reply_text(t(user_id, "ask_name"))  
        return  
    name = message.text.strip()[:50]  
    if not name:  
        await message.reply_text(t(user_id, "ask_name"))  
        return  
    with db() as conn:  
        conn.execute(  
            "UPDATE users SET name = ?, setup_step = 'age' WHERE user_id = ?",  
            (name, user_id),  
        )  
    await message.reply_text(t(user_id, "ask_age"))  
    return  

if step == "age":  
    try:  
        age = int(message.text.strip()) if message.text else 0  
    except ValueError:  
        age = 0  
    if not 18 <= age <= 120:  
        await message.reply_text(t(user_id, "bad_age"))  
        return  
    with db() as conn:  
        conn.execute(  
            "UPDATE users SET age = ?, setup_step = 'city' WHERE user_id = ?",  
            (age, user_id),  
        )  
    language = "en"  
    with db() as conn:  
        r = conn.execute("SELECT language FROM users WHERE user_id = ?", (user_id,)).fetchone()  
        if r and r["language"] in TEXT:  
            language = r["language"]  
    keyboard = InlineKeyboardMarkup([  
        [InlineKeyboardButton(city[language], callback_data=f"city:{key}")]  
        for key, city in CITIES.items()  
    ])  
    await message.reply_text(t(user_id, "ask_city"), reply_markup=keyboard)  
    return  

if step == "bio":  
    if not message.text or len(message.text.strip()) > 300:  
        await message.reply_text(t(user_id, "bad_bio"))  
        return  
    with db() as conn:  
        conn.execute(  
            "UPDATE users SET bio = ?, setup_step = 'photo' WHERE user_id = ?",  
            (message.text.strip(), user_id),  
        )  
    await message.reply_text(t(user_id, "ask_photo"))  
    return  

if step == "photo":  
    if message.photo:  
        file_id = message.photo[-1].file_id  
        with db() as conn:  
            conn.execute(  
                "UPDATE users SET photo_file_id = ?, setup_step = NULL WHERE user_id = ?",  
                (file_id, user_id),  
            )  
        await message.reply_text(t(user_id, "profile_saved"))  
        await show_menu(update.effective_chat.id, user_id, context)  
    else:  
        await message.reply_text(t(user_id, "photo_needed"))  
    return  

with db() as conn:  
    active = conn.execute(  
        """  
        SELECT CASE WHEN user1 = ? THEN user2 ELSE user1 END AS other_id  
        FROM matches WHERE active = 1 AND (user1 = ? OR user2 = ?)  
        LIMIT 1  
        """,  
        (user_id, user_id, user_id),  
    ).fetchone()  

if active:  
    other_id = active["other_id"]  
    with db() as conn:  
        is_blocked = conn.execute(  
            """  
            SELECT 1 FROM blocks  
            WHERE (blocker_id = ? AND blocked_id = ?)  
               OR (blocker_id = ? AND blocked_id = ?)  
            """,  
            (user_id, other_id, other_id, user_id),  
        ).fetchone()  
    if is_blocked:  
        await message.reply_text(t(user_id, "chat_not_open"))  
        return  
    try:  
        await context.bot.copy_message(  
            chat_id=other_id,  
            from_chat_id=update.effective_chat.id,  
            message_id=message.message_id,  
        )  
    except Exception:  
        await message.reply_text(t(user_id, "chat_not_open"))  
else:  
    await message.reply_text(t(user_id, "chat_not_open"))

async def city_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
query = update.callback_query
await query.answer()
user_id = query.from_user.id
city_key = query.data.split(":", 1)[1]
if city_key not in CITIES:
return
with db() as conn:
conn.execute(
"UPDATE users SET city = ?, setup_step = 'bio' WHERE user_id = ?",
(city_key, user_id),
)
await query.message.reply_text(t(user_id, "ask_bio"))

def main():
if not TOKEN:
raise RuntimeError("Set TELEGRAM_BOT_TOKEN in your environment or .env file.")

init_db()  
app = Application.builder().token(TOKEN).build()  

app.add_handler(CommandHandler("start", start_command))  
app.add_handler(CommandHandler("menu", menu_command))  
app.add_handler(CommandHandler("matches", matches_command))  
app.add_handler(CommandHandler("help", help_command))  
app.add_handler(CommandHandler("skip", skip_command))  
app.add_handler(CommandHandler("stopchat", stopchat_command))  
app.add_handler(CallbackQueryHandler(city_callback, pattern=r"^city:"))  
app.add_handler(CallbackQueryHandler(handle_callback))  
app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))  

print("NEXO CHAT is running. Press Ctrl+C to stop.")  
app.run_polling()

if name == "main":
main()
