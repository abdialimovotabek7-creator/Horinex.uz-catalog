import os
import re
import time
import shutil
import sqlite3
import asyncio
from datetime import datetime
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
import uvicorn

# ================= SOZLAMALAR =================
BOT_TOKEN=BOT_TOKEN="Token for the bot Horinex.uz @Horinex_uz_bot has been revoked. New token is:9159574595:AAFAVpF77"
OWNER_ID = 8862675929 # O'zingizning Telegram ID raqamingiz
WEBAPP_URL="https://horinex-uz-catalog.onrender.com"

BAD_WORDS = ["18+", "porno", "sex", "xxx", "fahsh", "yalang'och", "erotika"]
# ==============================================

os.makedirs("uploads", exist_ok=True)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
app = FastAPI()
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

conn = sqlite3.connect("catalog_vip.db", check_same_thread=False)
cursor = conn.cursor()

cursor.executescript("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT,
    username TEXT,
    role TEXT DEFAULT 'user',
    status TEXT DEFAULT 'new',
    warnings INTEGER DEFAULT 0,
    mute_until INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    full_name TEXT,
    action TEXT,
    time_str TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    genre TEXT,
    title TEXT,
    description TEXT,
    cover_url TEXT,
    author_id INTEGER,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER,
    ep_title TEXT,
    media_url TEXT,
    media_type TEXT,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER,
    post_id INTEGER,
    PRIMARY KEY (user_id, post_id)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    full_name TEXT,
    role TEXT,
    text TEXT,
    media_url TEXT DEFAULT '',
    media_type TEXT DEFAULT '',
    is_pinned INTEGER DEFAULT 0,
    created_at INTEGER
);
""")
conn.commit()

cursor.execute("SELECT COUNT(*) FROM chat_messages WHERE is_pinned = 1")
if cursor.fetchone()[0] == 0:
    cursor.execute(
        "INSERT INTO chat_messages (user_id, full_name, role, text, is_pinned, created_at) VALUES (?, ?, ?, ?, 1, ?)",
        (OWNER_ID, "Katalog Egasi", "owner", "📌 Umumiy muhokama chatiga xush kelibsiz! Boshqa guruh havolalari va 18+ kontent qat'iyan taqiqlanadi.", int(time.time()))
    )
    conn.commit()


def now_str():
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def log_activity(user_id: int, full_name: str, action: str):
    cursor.execute(
        "INSERT INTO activity_logs (user_id, full_name, action, time_str) VALUES (?, ?, ?, ?)",
        (user_id, full_name, action, now_str())
    )
    conn.commit()


def get_or_create_user(user_id: int, full_name: str = "A'zo", username: str = ""):
    role = "owner" if user_id == OWNER_ID else "user"
    default_status = "active" if user_id == OWNER_ID else "new"
    cursor.execute("SELECT user_id, full_name, role, status, warnings, mute_until FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    if not row:
        cursor.execute(
            "INSERT INTO users (user_id, full_name, username, role, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, full_name, username, role, default_status)
        )
        conn.commit()
        return {"user_id": user_id, "full_name": full_name, "role": role, "status": default_status, "warnings": 0, "mute_until": 0}
    return {"user_id": row[0], "full_name": row[1], "role": row[2], "status": row[3], "warnings": row[4], "mute_until": row[5]}


def save_uploaded_file(file: UploadFile) -> tuple[str, str]:
    ext = os.path.splitext(file.filename)[1].lower()
    filename = f"{int(time.time() * 1000)}{ext}"
    filepath = os.path.join("uploads", filename)
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    media_type = "video" if ext in [".mp4", ".mov", ".webm", ".mkv"] else "image"
    return f"/uploads/{filename}", media_type


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    get_or_create_user(message.from_user.id, message.from_user.full_name, message.from_user.username or "")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌌 Katalogni ochish", web_app=WebAppInfo(url=WEBAPP_URL))]
    ])
    await message.answer(
        "✨ **Anime • Drama • Manhwa** katalogiga xush kelibsiz!\n"
        "Katalogga kirish uchun pastdagi tugmani bosing:",
        reply_markup=kb,
        parse_mode="Markdown"
    )


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/init")
async def api_init(request: Request):
    data = await request.json()
    user_id = int(data.get("user_id", 0))
    user = get_or_create_user(user_id, data.get("full_name", "Mehmon"), data.get("username", ""))

    if data.get("first_load") and user["status"] == "active" and user["role"] != "owner":
        log_activity(user_id, user["full_name"], "🟢 Katalogga kirdi")

    cursor.execute("SELECT id, category, genre, title, description, cover_url FROM posts ORDER BY id DESC")
    posts = [
        {"id": r[0], "category": r[1], "genre": r[2], "title": r[3], "description": r[4], "cover_url": r[5]}
        for r in cursor.fetchall()
    ]

    cursor.execute("SELECT post_id FROM favorites WHERE user_id = ?", (user_id,))
    fav_ids = [r[0] for r in cursor.fetchall()]

    cursor.execute("SELECT id, user_id, full_name, role, text, media_url, media_type, is_pinned FROM chat_messages ORDER BY is_pinned DESC, id ASC LIMIT 120")
    messages = [
        {"id": r[0], "user_id": r[1], "full_name": r[2], "role": r[3], "text": r[4], "media_url": r[5], "media_type": r[6], "is_pinned": r[7]}
        for r in cursor.fetchall()
    ]

    users_list = []
    logs_list = []
    if user["role"] == "owner":
        cursor.execute("SELECT user_id, full_name, username, role, status, warnings FROM users")
        users_list = [
            {"user_id": r[0], "full_name": r[1], "username": r[2], "role": r[3], "status": r[4], "warnings": r[5]}
            for r in cursor.fetchall()
        ]
        cursor.execute("SELECT full_name, action, time_str FROM activity_logs ORDER BY id DESC LIMIT 50")
        logs_list = [{"full_name": r[0], "action": r[1], "time_str": r[2]} for r in cursor.fetchall()]

    return {
        "user": user,
        "posts": posts,
        "fav_ids": fav_ids,
        "messages": messages,
        "users_list": users_list,
        "logs_list": logs_list
    }


@app.post("/api/enter_catalog")
async def api_enter_catalog(request: Request):
    data = await request.json()
    user_id = int(data.get("user_id"))
    user = get_or_create_user(user_id)

    if user["status"] == "banned":
        return {"status": "blocked", "message": "🚫 Siz Ega tomonidan katalogdan chiqarib yuborilgansiz va bloklangansiz!"}

    if user["status"] == "new":
        cursor.execute("UPDATE users SET status = 'active' WHERE user_id = ?", (user_id,))
        conn.commit()
        log_activity(user_id, user["full_name"], "🟢 Katalogga qo'shildi")

    return {"status": "ok"}


@app.post("/api/leave_catalog")
async def api_leave_catalog(request: Request):
    data = await request.json()
    user_id = int(data.get("user_id"))
    if user_id == OWNER_ID:
        return {"status": "error"}
    user = get_or_create_user(user_id)
    if user["status"] != "banned":
        cursor.execute("UPDATE users SET status = 'new' WHERE user_id = ?", (user_id,))
        conn.commit()
        log_activity(user_id, user["full_name"], "🟡 Katalogdan chiqib ketdi")
    return {"status": "ok"}


@app.post("/api/create_post")
async def api_create_post(
    user_id: int = Form(...),
    category: str = Form(...),
    genre: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    cover: UploadFile = File(...)
):
    user = get_or_create_user(user_id)
    if user["role"] not in ["owner", "admin"]:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q!")
    cover_url, _ = save_uploaded_file(cover)
    cursor.execute(
        "INSERT INTO posts (category, genre, title, description, cover_url, author_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (category, genre, title, description, cover_url, user_id, int(time.time()))
    )
    conn.commit()
    return {"status": "ok"}


@app.get("/api/episodes/{post_id}")
async def api_get_episodes(post_id: int):
    cursor.execute("SELECT id, ep_title, media_url, media_type FROM episodes WHERE post_id = ? ORDER BY id ASC", (post_id,))
    return {"episodes": [{"id": r[0], "ep_title": r[1], "media_url": r[2], "media_type": r[3]} for r in cursor.fetchall()]}


@app.post("/api/add_episode")
async def api_add_episode(
    user_id: int = Form(...),
    post_id: int = Form(...),
    ep_title: str = Form(...),
    media: UploadFile = File(...)
):
    user = get_or_create_user(user_id)
    if user["role"] not in ["owner", "admin"]:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q!")
    media_url, media_type = save_uploaded_file(media)
    cursor.execute(
        "INSERT INTO episodes (post_id, ep_title, media_url, media_type, created_at) VALUES (?, ?, ?, ?, ?)",
        (post_id, ep_title, media_url, media_type, int(time.time()))
    )
    conn.commit()
    return {"status": "ok"}


@app.post("/api/delete_item")
async def api_delete_item(request: Request):
    data = await request.json()
    if int(data.get("user_id")) != OWNER_ID:
