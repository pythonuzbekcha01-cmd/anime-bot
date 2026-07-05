# ============================================================
#   ANIME/KINO TELEGRAM BOT — BITTA FAYLDA
#   (config, database, keyboards, states, bot — barchasi shu yerda)
# ============================================================

import asyncio
import logging

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.exceptions import TelegramBadRequest
import aiosqlite
from datetime import datetime


logging.basicConfig(level=logging.INFO)


# ============================================================
#  SOZLAMALAR — shu qismni albatta to'ldiring!
# ============================================================
BOT_TOKEN = "8859141548:AAHnZzTRKTHJ3bKpNpk7KMSKjQfQM6o3GOM"
SUPER_ADMIN_ID = 8249204954
DB_PATH = "bot_database.db"


# ============================================================
#  FSM HOLATLAR
# ============================================================
class AddMovie(StatesGroup):
    poster = State()
    title = State()
    code = State()
    genre = State()
    rating = State()


class AddEpisode(StatesGroup):
    code = State()
    number = State()
    video = State()


class AddChannel(StatesGroup):
    waiting = State()


class AddAdmin(StatesGroup):
    waiting = State()


class Broadcast(StatesGroup):
    waiting = State()


class AddShort(StatesGroup):
    video = State()
    caption = State()


class PreparePost(StatesGroup):
    content = State()
    choosing_channel = State()


class SearchCode(StatesGroup):
    waiting = State()


class SearchName(StatesGroup):
    waiting = State()


# ============================================================
#  MA'LUMOTLAR BAZASI FUNKSIYALARI
# ============================================================
async def init_db():
    """Baza va jadvallarni yaratadi (birinchi ishga tushirishda)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                title TEXT,
                genre TEXT,
                poster_file_id TEXT,
                video_file_id TEXT,
                rating REAL DEFAULT 0,
                views INTEGER DEFAULT 0,
                added_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER,
                episode_number INTEGER,
                video_file_id TEXT,
                UNIQUE(movie_id, episode_number)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS shorts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_file_id TEXT,
                caption TEXT,
                added_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT,
                title TEXT,
                url TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                name TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                joined_at TEXT
            )
        """)
        # Bosh adminni avtomatik qo'shish
        await db.execute(
            "INSERT OR IGNORE INTO admins (user_id, name) VALUES (?, ?)",
            (SUPER_ADMIN_ID, "Bosh admin")
        )
        await db.commit()


# ---------------- USERS ----------------

async def add_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, joined_at) VALUES (?, ?)",
            (user_id, datetime.now().isoformat())
        )
        await db.commit()


async def get_all_user_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT user_id FROM users")
        rows = await cursor.fetchall()
        return [r[0] for r in rows]


async def count_users():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]


# ---------------- ADMINS ----------------

async def is_admin(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return row is not None


async def add_admin(user_id: int, name: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO admins (user_id, name) VALUES (?, ?)",
            (user_id, name)
        )
        await db.commit()


async def remove_admin(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        await db.commit()


async def list_admins():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT user_id, name FROM admins")
        return await cursor.fetchall()


# ---------------- CHANNELS (majburiy obuna) ----------------

async def add_channel(chat_id: str, title: str, url: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO channels (chat_id, title, url) VALUES (?, ?, ?)",
            (chat_id, title, url)
        )
        await db.commit()


async def list_channels():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT id, chat_id, title, url FROM channels")
        return await cursor.fetchall()


async def remove_channel(channel_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM channels WHERE id = ?", (channel_id,))
        await db.commit()


# ---------------- MOVIES ----------------

async def add_movie(code, title, genre, poster_file_id, video_file_id, rating):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO movies (code, title, genre, poster_file_id, video_file_id, rating, views, added_at)
               VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
            (code, title, genre, poster_file_id, video_file_id, rating, datetime.now().isoformat())
        )
        await db.commit()


async def get_movie_by_code(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM movies WHERE code = ?", (code,))
        return await cursor.fetchone()


async def get_movie_by_id(movie_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM movies WHERE id = ?", (movie_id,))
        return await cursor.fetchone()


async def search_movies_by_name(name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies WHERE title LIKE ? ORDER BY added_at DESC LIMIT 20",
            (f"%{name}%",)
        )
        return await cursor.fetchall()


async def get_movies_by_genre(genre: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies WHERE genre = ? ORDER BY added_at DESC LIMIT 30",
            (genre,)
        )
        return await cursor.fetchall()


async def get_all_genres():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT DISTINCT genre FROM movies")
        rows = await cursor.fetchall()
        return [r[0] for r in rows if r[0]]


async def get_latest_movies(limit=15):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies ORDER BY added_at DESC LIMIT ?", (limit,)
        )
        return await cursor.fetchall()


async def get_top_rated_movies(limit=15):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies ORDER BY rating DESC LIMIT ?", (limit,)
        )
        return await cursor.fetchall()


async def get_most_viewed_movies(limit=15):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies ORDER BY views DESC LIMIT ?", (limit,)
        )
        return await cursor.fetchall()


async def get_all_movies(offset=0, limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM movies ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)
        )
        return await cursor.fetchall()


async def count_movies():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM movies")
        row = await cursor.fetchone()
        return row[0]


async def increment_views(movie_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE movies SET views = views + 1 WHERE id = ?", (movie_id,))
        await db.commit()


async def delete_movie(movie_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        await db.commit()


# ---------------- EPISODES (qismlar) ----------------

async def add_episode(movie_id: int, episode_number: int, video_file_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO episodes (movie_id, episode_number, video_file_id)
               VALUES (?, ?, ?)
               ON CONFLICT(movie_id, episode_number)
               DO UPDATE SET video_file_id = excluded.video_file_id""",
            (movie_id, episode_number, video_file_id)
        )
        await db.commit()


async def get_episodes(movie_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, movie_id, episode_number, video_file_id FROM episodes WHERE movie_id = ? ORDER BY episode_number ASC",
            (movie_id,)
        )
        return await cursor.fetchall()


async def get_episode(movie_id: int, episode_number: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, movie_id, episode_number, video_file_id FROM episodes WHERE movie_id = ? AND episode_number = ?",
            (movie_id, episode_number)
        )
        return await cursor.fetchone()


async def count_episodes(movie_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM episodes WHERE movie_id = ?", (movie_id,))
        row = await cursor.fetchone()
        return row[0]


async def delete_episode(episode_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM episodes WHERE id = ?", (episode_id,))
        await db.commit()


# ---------------- SHORTS ----------------

async def add_short(video_file_id: str, caption: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO shorts (video_file_id, caption, added_at) VALUES (?, ?, ?)",
            (video_file_id, caption, datetime.now().isoformat())
        )
        await db.commit()


async def get_random_short():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM shorts ORDER BY RANDOM() LIMIT 1")
        return await cursor.fetchone()


async def count_shorts():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM shorts")
        row = await cursor.fetchone()
        return row[0]


# ============================================================
#  KLAVIATURALAR
# ============================================================
# ================= FOYDALANUVCHI MENYUSI =================

def main_menu_kb():
    """/start bosilganda chiqadigan asosiy inline menyu."""
    kb = [
        [InlineKeyboardButton(text="🎬 Anime Izlash", callback_data="main:search")],
        [
            InlineKeyboardButton(text="👤 Kabinet", callback_data="main:cabinet"),
            InlineKeyboardButton(text="🎞 Shorts", callback_data="main:shorts"),
        ],
        [
            InlineKeyboardButton(text="📘 Qo'llanma", callback_data="main:guide"),
            InlineKeyboardButton(text="📢 Reklama", callback_data="main:ads"),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def search_menu_kb():
    """'Kino Izlash' bosilganda ochiladigan qidiruv menyusi."""
    kb = [
        [InlineKeyboardButton(text="🔢 Kod orqali izlash", callback_data="search:code")],
        [InlineKeyboardButton(text="🔤 Nom orqali izlash", callback_data="search:name")],
        [
            InlineKeyboardButton(text="🎭 Janr orqali izlash", callback_data="search:genre"),
            InlineKeyboardButton(text="🆕 So'nggi yuklanganlar", callback_data="search:latest"),
        ],
        [InlineKeyboardButton(text="🖼 Rasm orqali ma'lumot", callback_data="search:image")],
        [
            InlineKeyboardButton(text="⭐ Reytingi baland", callback_data="search:top"),
            InlineKeyboardButton(text="👁 Ko'p ko'rilgan", callback_data="search:views"),
        ],
        [
            InlineKeyboardButton(text="📚 Barcha Animelar", callback_data="search:all:0"),
            InlineKeyboardButton(text="📋 Animelar ro'yxati", callback_data="search:list:0"),
        ],
        [InlineKeyboardButton(text="◀️ Orqaga", callback_data="search:back")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def genre_kb(genres):
    kb = []
    row = []
    for i, g in enumerate(genres, 1):
        row.append(InlineKeyboardButton(text=g, callback_data=f"genre:{g}"))
        if i % 2 == 0:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="main:search")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def movie_list_kb(movies, back_callback="main:search"):
    """Qidiruv natijalarini tugmalar ro'yxati sifatida ko'rsatish."""
    kb = []
    for m in movies:
        movie_id, code = m[0], m[1]
        title = m[2]
        kb.append([InlineKeyboardButton(text=f"🎬 {title}", callback_data=f"movie:{movie_id}")])
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data=back_callback)])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def paginated_list_kb(movies, offset, has_more, prefix="search:all"):
    kb = []
    for m in movies:
        movie_id, title = m[0], m[2]
        kb.append([InlineKeyboardButton(text=f"🎬 {title}", callback_data=f"movie:{movie_id}")])
    nav_row = []
    if offset > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"{prefix}:{max(0, offset-10)}"))
    if has_more:
        nav_row.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"{prefix}:{offset+10}"))
    if nav_row:
        kb.append(nav_row)
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="main:search")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def movie_detail_kb(movie_id, has_video=True):
    kb = []
    if has_video:
        kb.append([InlineKeyboardButton(text="▶️ Tomosha qilish", callback_data=f"watch:{movie_id}")])
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="search:back")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def episodes_kb(movie_id, episodes):
    """Qismlar ro'yxatini tugmalar shaklida chiqaradi (6 tadan qatorga)."""
    kb = []
    row = []
    for i, ep in enumerate(episodes, 1):
        ep_number = ep[2]
        row.append(InlineKeyboardButton(text=f"{ep_number}-qism", callback_data=f"ep:{movie_id}:{ep_number}"))
        if i % 4 == 0:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="search:back")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def subscribe_kb(channels):
    kb = []
    for ch in channels:
        _, chat_id, title, url = ch
        kb.append([InlineKeyboardButton(text=f"📡 {title}", url=url)])
    kb.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ================= ADMIN MENYUSI =================

def admin_panel_kb():
    """Adminlar uchun doimiy (pastki) klaviatura."""
    kb = [
        [KeyboardButton(text="📡 Kanallar"), KeyboardButton(text="🎬 Kino")],
        [KeyboardButton(text="✉️ Xabar yuborish"), KeyboardButton(text="📝 Post tayyorlash")],
        [KeyboardButton(text="👮 Adminlar"), KeyboardButton(text="🎞 Shorts")],
        [KeyboardButton(text="🗂 Malumotlar"), KeyboardButton(text="📊 Statistika")],
        [KeyboardButton(text="🚪 Panelni yopish")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def cancel_kb():
    kb = [[KeyboardButton(text="❌ Bekor qilish")]]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def channels_admin_kb(channels):
    kb = []
    for ch in channels:
        ch_id, chat_id, title, url = ch
        kb.append([InlineKeyboardButton(text=f"❌ {title}", callback_data=f"chdel:{ch_id}")])
    kb.append([InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="chadd")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def admins_admin_kb(admins):
    kb = []
    for a in admins:
        user_id, name = a
        kb.append([InlineKeyboardButton(text=f"❌ {name or user_id}", callback_data=f"addel:{user_id}")])
    kb.append([InlineKeyboardButton(text="➕ Admin qo'shish", callback_data="adadd")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def confirm_movie_kb():
    kb = [
        [InlineKeyboardButton(text="✅ Saqlash", callback_data="movie_save")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="movie_cancel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ============================================================
#  BOT SOZLAMALARI
# ============================================================
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)


# ============================================================
#   YORDAMCHI FUNKSIYALAR
# ============================================================

async def is_subscribed(user_id: int) -> bool:
    """Foydalanuvchi barcha majburiy kanallarga obuna bo'lganmi tekshiradi."""
    channels = await list_channels()
    if not channels:
        return True
    for ch in channels:
        _, chat_id, title, url = ch
        try:
            member = await bot.get_chat_member(chat_id, user_id)
            if member.status in ("left", "kicked"):
                return False
        except Exception:
            return False
    return True


def movie_caption(movie, episode_count=0):
    _, code, title, genre, poster, video, rating, views, added_at = movie
    return (
        f"🎬 <b>{title}</b>\n\n"
        f"🔢 Kod: <code>{code}</code>\n"
        f"🎭 Janr: {genre}\n"
        f"⭐ Reyting: {rating}\n"
        f"👁 Ko'rilgan: {views} marta\n"
        f"🎞 Qismlar soni: {episode_count}"
    )


async def send_movie_detail(chat_id, movie):
    await increment_views(movie[0])
    episodes = await get_episodes(movie[0])
    caption = movie_caption(movie, len(episodes))

    if episodes:
        keyboard = episodes_kb(movie[0], episodes)
    else:
        keyboard = movie_detail_kb(movie[0], has_video=bool(movie[5]))

    poster = movie[4]
    if poster:
        await bot.send_photo(chat_id, poster, caption=caption, reply_markup=keyboard, parse_mode="HTML")
    else:
        await bot.send_message(chat_id, caption, reply_markup=keyboard, parse_mode="HTML")


# ============================================================
#   FOYDALANUVCHI QISMI — /start
# ============================================================

@router.message(CommandStart())
async def cmd_start(message: Message):
    await add_user(message.from_user.id)

    if not await is_subscribed(message.from_user.id):
        channels = await list_channels()
        await message.answer(
            "❗ Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling, "
            "so'ng \"✅ Tekshirish\" tugmasini bosing.",
            reply_markup=subscribe_kb(channels)
        )
        return

    await message.answer(
        "😀 Assalomu aleykum botimizga xush kelibsiz.\n\n"
        "🔥 Botimizda Kino'larni kanalimizga kirib yuklab olib, tomosha qilishingiz mumkin.",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "check_sub")
async def check_sub(callback: CallbackQuery):
    if await is_subscribed(callback.from_user.id):
        await callback.message.edit_text(
            "✅ Obuna tasdiqlandi! Endi botdan to'liq foydalanishingiz mumkin.",
        )
        await callback.message.answer(
            "😀 Xush kelibsiz! Quyidagi menyudan foydalaning:",
            reply_markup=main_menu_kb()
        )
    else:
        await callback.answer("❌ Siz hali barcha kanallarga obuna bo'lmadingiz!", show_alert=True)


# ============================================================
#   ASOSIY MENYU TUGMALARI
# ============================================================

@router.callback_query(F.data == "main:search")
async def main_search(callback: CallbackQuery):
    await callback.message.edit_text("🔎 Qidiruv turini tanlang:", reply_markup=search_menu_kb())


@router.callback_query(F.data == "main:cabinet")
async def main_cabinet(callback: CallbackQuery):
    user = callback.from_user
    text = (
        f"👤 <b>Sizning kabinetingiz</b>\n\n"
        f"Ism: {user.full_name}\n"
        f"ID: <code>{user.id}</code>\n"
        f"Username: @{user.username if user.username else '—'}"
    )
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=main_menu_kb())


@router.callback_query(F.data == "main:shorts")
async def main_shorts(callback: CallbackQuery):
    short = await get_random_short()
    if not short:
        await callback.answer("Hozircha Shorts mavjud emas.", show_alert=True)
        return
    _, video_file_id, caption, added_at = short
    await bot.send_video(callback.from_user.id, video_file_id, caption=caption or "🎞 Shorts")


@router.callback_query(F.data == "main:guide")
async def main_guide(callback: CallbackQuery):
    await callback.message.edit_text(
        "📘 <b>Qo'llanma</b>\n\n"
        "🎬 Kino Izlash — kod, nom, janr bo'yicha qidiring\n"
        "👤 Kabinet — profilingiz haqida ma'lumot\n"
        "🎞 Shorts — qisqa videolar\n\n"
        "Savol bo'lsa, admin bilan bog'laning.",
        parse_mode="HTML",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "main:ads")
async def main_ads(callback: CallbackQuery):
    await callback.message.edit_text(
        "📢 <b>Reklama</b>\n\nReklama joylashtirish uchun admin bilan bog'laning: @sizning_username",
        parse_mode="HTML",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "search:back")
async def search_back(callback: CallbackQuery):
    await callback.message.edit_text(
        "😀 Bosh menyu:", reply_markup=main_menu_kb()
    )


# ============================================================
#   QIDIRUV TURLARI
# ============================================================

@router.callback_query(F.data == "search:code")
async def search_by_code_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SearchCode.waiting)
    await callback.message.edit_text("🔢 Kino kodini kiriting (masalan: 1024):")


@router.message(SearchCode.waiting)
async def search_by_code_result(message: Message, state: FSMContext):
    await state.clear()
    movie = await get_movie_by_code(message.text.strip())
    if not movie:
        await message.answer("❌ Bunday kodli kino topilmadi.", reply_markup=search_menu_kb())
        return
    await send_movie_detail(message.chat.id, movie)


@router.callback_query(F.data == "search:name")
async def search_by_name_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SearchName.waiting)
    await callback.message.edit_text("🔤 Kino nomini kiriting:")


@router.message(SearchName.waiting)
async def search_by_name_result(message: Message, state: FSMContext):
    await state.clear()
    movies = await search_movies_by_name(message.text.strip())
    if not movies:
        await message.answer("❌ Hech narsa topilmadi.", reply_markup=search_menu_kb())
        return
    await message.answer(
        f"🔍 Topilgan natijalar ({len(movies)} ta):",
        reply_markup=movie_list_kb(movies)
    )


@router.callback_query(F.data == "search:genre")
async def search_by_genre(callback: CallbackQuery):
    genres = await get_all_genres()
    if not genres:
        await callback.answer("Hozircha janrlar mavjud emas.", show_alert=True)
        return
    await callback.message.edit_text("🎭 Janrni tanlang:", reply_markup=genre_kb(genres))


@router.callback_query(F.data.startswith("genre:"))
async def genre_result(callback: CallbackQuery):
    genre = callback.data.split(":", 1)[1]
    movies = await get_movies_by_genre(genre)
    if not movies:
        await callback.answer("Bu janrda hozircha kino yo'q.", show_alert=True)
        return
    await callback.message.edit_text(
        f"🎭 {genre} janridagi kinolar:", reply_markup=movie_list_kb(movies)
    )


@router.callback_query(F.data == "search:latest")
async def search_latest(callback: CallbackQuery):
    movies = await get_latest_movies()
    if not movies:
        await callback.answer("Hozircha kino yo'q.", show_alert=True)
        return
    await callback.message.edit_text("🆕 So'nggi yuklangan kinolar:", reply_markup=movie_list_kb(movies))


@router.callback_query(F.data == "search:top")
async def search_top(callback: CallbackQuery):
    movies = await get_top_rated_movies()
    if not movies:
        await callback.answer("Hozircha kino yo'q.", show_alert=True)
        return
    await callback.message.edit_text("⭐ Reytingi baland kinolar:", reply_markup=movie_list_kb(movies))


@router.callback_query(F.data == "search:views")
async def search_views(callback: CallbackQuery):
    movies = await get_most_viewed_movies()
    if not movies:
        await callback.answer("Hozircha kino yo'q.", show_alert=True)
        return
    await callback.message.edit_text("👁 Eng ko'p ko'rilgan kinolar:", reply_markup=movie_list_kb(movies))


@router.callback_query(F.data == "search:image")
async def search_image(callback: CallbackQuery):
    movies = await get_latest_movies(10)
    if not movies:
        await callback.answer("Hozircha kino yo'q.", show_alert=True)
        return
    await callback.message.edit_text(
        "🖼 Kino haqida rasmi orqali ma'lumot olish uchun ro'yxatdan tanlang:",
        reply_markup=movie_list_kb(movies)
    )


@router.callback_query(F.data.startswith("search:all:"))
async def search_all(callback: CallbackQuery):
    offset = int(callback.data.split(":")[2])
    movies = await get_all_movies(offset, 10)
    total = await count_movies()
    has_more = offset + 10 < total
    if not movies:
        await callback.answer("Kino topilmadi.", show_alert=True)
        return
    await callback.message.edit_text(
        f"📚 Barcha kinolar ({total} ta):",
        reply_markup=paginated_list_kb(movies, offset, has_more, prefix="search:all")
    )


@router.callback_query(F.data.startswith("search:list:"))
async def search_list(callback: CallbackQuery):
    offset = int(callback.data.split(":")[2])
    movies = await get_all_movies(offset, 20)
    total = await count_movies()
    if not movies:
        await callback.answer("Kino topilmadi.", show_alert=True)
        return
    lines = [f"🔢 <code>{m[1]}</code> — {m[2]}" for m in movies]
    text = f"📋 <b>Kino'lar ro'yxati</b> ({total} ta):\n\n" + "\n".join(lines)
    has_more = offset + 20 < total
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"search:list:{max(0, offset-20)}"))
    if has_more:
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"search:list:{offset+20}"))
    rows = [nav] if nav else []
    rows.append([InlineKeyboardButton(text="◀️ Orqaga", callback_data="main:search")])
    markup = InlineKeyboardMarkup(inline_keyboard=rows)
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("movie:"))
async def show_movie(callback: CallbackQuery):
    movie_id = int(callback.data.split(":")[1])
    movie = await get_movie_by_id(movie_id)
    if not movie:
        await callback.answer("Kino topilmadi.", show_alert=True)
        return
    await send_movie_detail(callback.from_user.id, movie)


@router.callback_query(F.data.startswith("watch:"))
async def watch_movie(callback: CallbackQuery):
    movie_id = int(callback.data.split(":")[1])
    movie = await get_movie_by_id(movie_id)
    if not movie or not movie[5]:
        await callback.answer("Video mavjud emas.", show_alert=True)
        return
    await bot.send_video(callback.from_user.id, movie[5], caption=f"🎬 {movie[2]}")


@router.callback_query(F.data.startswith("ep:"))
async def watch_episode(callback: CallbackQuery):
    _, movie_id, ep_number = callback.data.split(":")
    movie_id, ep_number = int(movie_id), int(ep_number)
    episode = await get_episode(movie_id, ep_number)
    movie = await get_movie_by_id(movie_id)
    if not episode:
        await callback.answer("Bu qism topilmadi.", show_alert=True)
        return
    title = movie[2] if movie else ""
    await bot.send_video(
        callback.from_user.id, episode[3],
        caption=f"🎬 {title} — {ep_number}-qism"
    )
    await callback.answer()


# ============================================================
#   ADMIN PANELI
# ============================================================

@router.message(Command("panel"))
async def admin_panel(message: Message):
    if not await is_admin(message.from_user.id):
        await message.answer("⛔ Sizda administrator huquqi yo'q.")
        return
    await message.answer("✨ Administrator paneli", reply_markup=admin_panel_kb())


@router.message(F.text == "🚪 Panelni yopish")
async def close_panel(message: Message):
    await message.answer("Panel yopildi.", reply_markup=ReplyKeyboardRemove())


# ---------------- KANALLAR ----------------

@router.message(F.text == "📡 Kanallar")
async def admin_channels(message: Message):
    if not await is_admin(message.from_user.id):
        return
    channels = await list_channels()
    text = "📡 Majburiy obuna kanallari:" if channels else "📡 Hozircha kanal qo'shilmagan."
    await message.answer(text, reply_markup=channels_admin_kb(channels))


@router.callback_query(F.data == "chadd")
async def channel_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddChannel.waiting)
    await callback.message.answer(
        "➕ Kanalni shu formatda yuboring:\n\n"
        "<code>@kanal_username | Kanal nomi</code>\n\n"
        "Eslatma: bot o'sha kanalda ADMIN bo'lishi shart (a'zolarni tekshirish uchun).",
        parse_mode="HTML"
    )


@router.message(AddChannel.waiting)
async def channel_add_finish(message: Message, state: FSMContext):
    try:
        username, title = [p.strip() for p in message.text.split("|", 1)]
        url = f"https://t.me/{username.lstrip('@')}"
        await add_channel(username, title, url)
        await message.answer(f"✅ Kanal qo'shildi: {title}")
    except Exception:
        await message.answer("❌ Format noto'g'ri. Namuna: @kanal_username | Kanal nomi")
    await state.clear()


@router.callback_query(F.data.startswith("chdel:"))
async def channel_delete(callback: CallbackQuery):
    channel_id = int(callback.data.split(":")[1])
    await remove_channel(channel_id)
    channels = await list_channels()
    await callback.message.edit_text(
        "📡 Majburiy obuna kanallari:" if channels else "📡 Hozircha kanal qo'shilmagan.",
        reply_markup=channels_admin_kb(channels)
    )


# ---------------- KINO QO'SHISH ----------------

@router.message(F.text == "🎬 Kino")
async def admin_movie_menu(message: Message):
    if not await is_admin(message.from_user.id):
        return
    total = await count_movies()
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Yangi kino/anime qo'shish", callback_data="movie_add_start")],
        [InlineKeyboardButton(text="🎞 Qism qo'shish", callback_data="episode_add_start")],
        [InlineKeyboardButton(text="📃 Kino'larni boshqarish", callback_data="search:all:0")],
    ])
    await message.answer(f"🎬 Bazada {total} ta kino/anime bor.", reply_markup=markup)


@router.callback_query(F.data == "movie_add_start")
async def movie_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddMovie.poster)
    await callback.message.answer("🖼 Kino/anime uchun poster (rasm) yuboring:")


@router.message(AddMovie.poster, F.photo)
async def movie_add_poster(message: Message, state: FSMContext):
    await state.update_data(poster=message.photo[-1].file_id)
    await state.set_state(AddMovie.title)
    await message.answer("✍️ Nomini kiriting:")


@router.message(AddMovie.title)
async def movie_add_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await state.set_state(AddMovie.code)
    await message.answer("🔢 Noyob kod kiriting (masalan: 1001):")


@router.message(AddMovie.code)
async def movie_add_code(message: Message, state: FSMContext):
    code = message.text.strip()
    existing = await get_movie_by_code(code)
    if existing:
        await message.answer("❌ Bu kod band. Boshqa kod kiriting:")
        return
    await state.update_data(code=code)
    await state.set_state(AddMovie.genre)
    await message.answer("🎭 Janrini kiriting (masalan: Aksiya):")


@router.message(AddMovie.genre)
async def movie_add_genre(message: Message, state: FSMContext):
    await state.update_data(genre=message.text.strip())
    await state.set_state(AddMovie.rating)
    await message.answer("⭐ Reytingini kiriting (masalan: 8.5):")


@router.message(AddMovie.rating)
async def movie_add_rating(message: Message, state: FSMContext):
    try:
        rating = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer("❌ Raqam kiriting, masalan: 8.5")
        return
    data = await state.get_data()
    await add_movie(
        code=data["code"], title=data["title"], genre=data["genre"],
        poster_file_id=data["poster"], video_file_id=None, rating=rating
    )
    await state.clear()
    await message.answer(
        f"✅ \"{data['title']}\" muvaffaqiyatli qo'shildi!\n\n"
        f"🎞 Endi \"🎬 Kino\" → \"🎞 Qism qo'shish\" orqali qismlarini (1-qism, 2-qism...) yuklashingiz mumkin.",
        reply_markup=admin_panel_kb()
    )


@router.callback_query(F.data == "episode_add_start")
async def episode_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddEpisode.code)
    await callback.message.answer("🔢 Qaysi kino/animeга qism qo'shmoqchisiz? Uning kodini yuboring:")


@router.message(AddEpisode.code)
async def episode_add_code(message: Message, state: FSMContext):
    movie = await get_movie_by_code(message.text.strip())
    if not movie:
        await message.answer("❌ Bunday kodli kino/anime topilmadi. Qaytadan kod yuboring:")
        return
    await state.update_data(movie_id=movie[0], movie_title=movie[2])
    existing_count = await count_episodes(movie[0])
    await state.set_state(AddEpisode.number)
    await message.answer(
        f"✅ \"{movie[2]}\" topildi (hozircha {existing_count} ta qism bor).\n\n"
        f"🔢 Nechanchi qism ekanini kiriting (masalan: 1):"
    )


@router.message(AddEpisode.number)
async def episode_add_number(message: Message, state: FSMContext):
    try:
        number = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Faqat raqam kiriting, masalan: 1")
        return
    await state.update_data(number=number)
    await state.set_state(AddEpisode.video)
    await message.answer(f"🎥 {number}-qism videosini yuboring:")


@router.message(AddEpisode.video, F.video)
async def episode_add_video(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_episode(data["movie_id"], data["number"], message.video.file_id)
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Yana qism qo'shish", callback_data="episode_add_more")],
        [InlineKeyboardButton(text="✅ Tugatish", callback_data="episode_add_done")],
    ])
    await state.update_data(number=None, video=None)
    await message.answer(
        f"✅ \"{data['movie_title']}\" — {data['number']}-qism qo'shildi!",
        reply_markup=markup
    )


@router.callback_query(F.data == "episode_add_more")
async def episode_add_more(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.set_state(AddEpisode.number)
    await callback.message.answer(f"🔢 \"{data['movie_title']}\" uchun nechanchi qism? Raqamini kiriting:")


@router.callback_query(F.data == "episode_add_done")
async def episode_add_done(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("✅ Qismlar saqlandi.", reply_markup=admin_panel_kb())


# ---------------- XABAR YUBORISH (BROADCAST) ----------------

@router.message(F.text == "✉️ Xabar yuborish")
async def broadcast_start(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.set_state(Broadcast.waiting)
    await message.answer("✉️ Barcha foydalanuvchilarga yuboriladigan xabarni yuboring:", reply_markup=cancel_kb())


@router.message(Broadcast.waiting, F.text == "❌ Bekor qilish")
async def broadcast_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=admin_panel_kb())


@router.message(Broadcast.waiting)
async def broadcast_send(message: Message, state: FSMContext):
    await state.clear()
    user_ids = await get_all_user_ids()
    sent, failed = 0, 0
    status = await message.answer(f"⏳ Yuborilmoqda... (0/{len(user_ids)})")
    for uid in user_ids:
        try:
            await message.copy_to(uid)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await status.edit_text(f"✅ Yuborildi: {sent} ta\n❌ Yuborilmadi: {failed} ta")
    await message.answer("Admin panel:", reply_markup=admin_panel_kb())


# ---------------- POST TAYYORLASH ----------------

@router.message(F.text == "📝 Post tayyorlash")
async def post_prepare_start(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.set_state(PreparePost.content)
    await message.answer("📝 Kanalga yuboriladigan post (matn/rasm/video) yuboring:", reply_markup=cancel_kb())


@router.message(PreparePost.content, F.text == "❌ Bekor qilish")
async def post_prepare_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=admin_panel_kb())


@router.message(PreparePost.content)
async def post_prepare_content(message: Message, state: FSMContext):
    await state.update_data(chat_id=message.chat.id, message_id=message.message_id)
    channels = await list_channels()
    if not channels:
        await message.answer("❌ Avval kamida bitta kanal qo'shing (📡 Kanallar bo'limi).", reply_markup=admin_panel_kb())
        await state.clear()
        return
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=ch[2], callback_data=f"postto:{ch[1]}")] for ch in channels
    ])
    await state.set_state(PreparePost.choosing_channel)
    await message.answer("📡 Qaysi kanalga yuborilsin?", reply_markup=markup)


@router.callback_query(PreparePost.choosing_channel, F.data.startswith("postto:"))
async def post_prepare_send(callback: CallbackQuery, state: FSMContext):
    chat_id = callback.data.split(":", 1)[1]
    data = await state.get_data()
    try:
        await bot.copy_message(chat_id, data["chat_id"], data["message_id"])
        await callback.message.edit_text("✅ Post kanalga yuborildi!")
    except Exception as e:
        await callback.message.edit_text(f"❌ Xatolik: {e}")
    await state.clear()


# ---------------- ADMINLAR ----------------

@router.message(F.text == "👮 Adminlar")
async def admin_admins(message: Message):
    if not await is_admin(message.from_user.id):
        return
    admins = await list_admins()
    await message.answer("👮 Adminlar ro'yxati:", reply_markup=admins_admin_kb(admins))


@router.callback_query(F.data == "adadd")
async def admin_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddAdmin.waiting)
    await callback.message.answer("➕ Yangi adminning Telegram ID raqamini yuboring:")


@router.message(AddAdmin.waiting)
async def admin_add_finish(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Faqat raqam (ID) yuboring.")
        return
    await add_admin(user_id)
    await state.clear()
    await message.answer(f"✅ {user_id} admin qilib tayinlandi.")


@router.callback_query(F.data.startswith("addel:"))
async def admin_delete(callback: CallbackQuery):
    user_id = int(callback.data.split(":")[1])
    if user_id == SUPER_ADMIN_ID:
        await callback.answer("Bosh adminni o'chirib bo'lmaydi!", show_alert=True)
        return
    await remove_admin(user_id)
    admins = await list_admins()
    await callback.message.edit_text("👮 Adminlar ro'yxati:", reply_markup=admins_admin_kb(admins))


# ---------------- SHORTS (ADMIN) ----------------

@router.message(F.text == "🎞 Shorts")
async def admin_shorts(message: Message):
    if not await is_admin(message.from_user.id):
        return
    total = await count_shorts()
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Shorts qo'shish", callback_data="short_add")]
    ])
    await message.answer(f"🎞 Bazada {total} ta Shorts bor.", reply_markup=markup)


@router.callback_query(F.data == "short_add")
async def short_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddShort.video)
    await callback.message.answer("🎥 Shorts videosini yuboring:")


@router.message(AddShort.video, F.video)
async def short_add_video(message: Message, state: FSMContext):
    await state.update_data(video=message.video.file_id)
    await state.set_state(AddShort.caption)
    await message.answer("✍️ Sarlavha/tavsif kiriting (yoki '-' yuboring):")


@router.message(AddShort.caption)
async def short_add_caption(message: Message, state: FSMContext):
    caption = "" if message.text.strip() == "-" else message.text.strip()
    data = await state.get_data()
    await add_short(data["video"], caption)
    await state.clear()
    await message.answer("✅ Shorts qo'shildi!", reply_markup=admin_panel_kb())


# ---------------- MALUMOTLAR / STATISTIKA ----------------

@router.message(F.text == "🗂 Malumotlar")
async def admin_data(message: Message):
    if not await is_admin(message.from_user.id):
        return
    movies = await count_movies()
    users = await count_users()
    shorts = await count_shorts()
    channels = await list_channels()
    admins = await list_admins()
    text = (
        "🗂 <b>Umumiy ma'lumotlar</b>\n\n"
        f"🎬 Kinolar: {movies} ta\n"
        f"👥 Foydalanuvchilar: {users} ta\n"
        f"🎞 Shorts: {shorts} ta\n"
        f"📡 Kanallar: {len(channels)} ta\n"
        f"👮 Adminlar: {len(admins)} ta"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(F.text == "📊 Statistika")
async def admin_stats(message: Message):
    if not await is_admin(message.from_user.id):
        return
    users = await count_users()
    movies = await count_movies()
    top = await get_top_rated_movies(3)
    top_text = "\n".join([f"  • {m[2]} — ⭐{m[6]}" for m in top]) or "  —"
    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Jami foydalanuvchilar: {users}\n"
        f"🎬 Jami kinolar: {movies}\n\n"
        f"🏆 Top 3 (reyting bo'yicha):\n{top_text}"
    )
    await message.answer(text, parse_mode="HTML")


# ============================================================
#   ISHGA TUSHIRISH
# ============================================================

async def main():
    await init_db()
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

