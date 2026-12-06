import os, json, time, sqlite3, asyncio, logging
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()


OWNER_ID = 8862675929
WEBAPP_URL = "https://horinex-uz-catalog.onrender.com"
BAD_WORDS = ["18+", "porno", "sex", "xxx", "fahsh", "yalang'och", "erotika", "jalab", "sik", "kot", "qo'toq", "am", "gandon", "blyat", "suka", "nahuy"]
LINK_TRIGGERS = ["http://", "https://", "t.me/", "@", ".uz", ".com", ".ru", ".net", "www."]

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
os.makedirs("uploads", exist_ok=True)
DB_PATH = "horinex.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('owner_badge', 'Ega')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('direct_link', 'https://t.me')")
    c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, username TEXT, role TEXT DEFAULT 'member', status TEXT DEFAULT 'active', warnings INTEGER DEFAULT 0, mute_until REAL DEFAULT 0, joined_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS topics (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, title TEXT, genres TEXT, cover_url TEXT, desc TEXT, is_closed INTEGER DEFAULT 1, created_by INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS episodes (id INTEGER PRIMARY KEY AUTOINCREMENT, topic_id INTEGER, name TEXT, file_url TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, user_name TEXT, badge TEXT, text TEXT, is_sticker INTEGER DEFAULT 0, time_str TEXT)")
    conn.commit()
    conn.close()

init_db()

async def notify_owner(text: str):
    try:
        await bot.send_message(OWNER_ID, text, parse_mode="HTML")
    except Exception:
        pass

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎬 Horinex Katalogga kirish", web_app=WebAppInfo(url=WEBAPP_URL))]])
    await message.answer(f"Assalomu alaykum, <b>{message.from_user.full_name}</b>!\n<b>Horinex.uz</b> — Anime, Drama va Manhwa katalogiga xush kelibsiz.", parse_mode="HTML", reply_markup=kb)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        task = asyncio.create_task(dp.start_polling(bot))
    except Exception as e:
        logging.error(f"BOT TOKEN XATOSI: {e}")
    yield
    if task:
        task.cancel()
    await bot.session.close()


app = FastAPI(lifespan=lifespan)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.post("/api/init")
async def api_init(request: Request):
    data = await request.json()
    uid = int(data.get("user_id") or 0)
    name = data.get("name") or "Mehmon"
    username = data.get("username") or ""
    conn = get_db()
    c = conn.cursor()
    user = c.execute("SELECT * FROM users WHERE user_id = ?", (uid,)).fetchone()
    if uid == OWNER_ID and not user:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        c.execute("INSERT INTO users (user_id, name, username, role, status, joined_at) VALUES (?, ?, ?, 'owner', 'active', ?)", (uid, name, username, now))
        conn.commit()
        user = c.execute("SELECT * FROM users WHERE user_id = ?", (uid,)).fetchone()
    status = "active" if uid == OWNER_ID else (user["status"] if user else "new")
    if status == "banned":
        conn.close()
        return JSONResponse({"status": "banned"})
    is_joined = (status == "active")
    role = "owner" if uid == OWNER_ID else (user["role"] if user else "guest")
    owner_badge = c.execute("SELECT value FROM settings WHERE key='owner_badge'").fetchone()["value"]
    direct_link = c.execute("SELECT value FROM settings WHERE key='direct_link'").fetchone()["value"]
    topics_rows = c.execute("SELECT * FROM topics ORDER BY id DESC").fetchall()
    topics = []
    for t in topics_rows:
        if role not in ("owner", "admin") and t["is_closed"] == 0:
            continue
        eps = c.execute("SELECT * FROM episodes WHERE topic_id = ? ORDER BY id ASC", (t["id"],)).fetchall()
        topics.append({"id": t["id"], "category": t["category"], "title": t["title"], "genres": json.loads(t["genres"]), "cover_url": t["cover_url"], "desc": t["desc"], "is_closed": t["is_closed"], "episodes": [{"id": e["id"], "name": e["name"], "file_url": e["file_url"]} for e in eps]})
    msgs = c.execute("SELECT * FROM chat_messages ORDER BY id DESC LIMIT 60").fetchall()
    chat_list = [dict(m) for m in reversed(msgs)]
    users_list = [dict(u) for u in c.execute("SELECT * FROM users ORDER BY joined_at DESC").fetchall()] if uid == OWNER_ID else []
    conn.close()
    return JSONResponse({"status": status, "is_joined": is_joined, "role": role, "owner_badge": owner_badge, "direct_link": direct_link if uid == OWNER_ID else "", "topics": topics, "chat": chat_list, "users": users_list})

@app.post("/api/join")
async def api_join(request: Request):
    data = await request.json()
    uid = int(data.get("user_id") or 0)
    name = data.get("name") or "Foydalanuvchi"
    username = data.get("username") or ""
    if uid == 0:
        return JSONResponse({"ok": False})
    conn = get_db()
    c = conn.cursor()
    exists = c.execute("SELECT * FROM users WHERE user_id = ?", (uid,)).fetchone()
    if exists and exists["status"] == "banned":
        conn.close()
        return JSONResponse({"ok": False, "banned": True})
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    u_tag = f"@{username}" if username else "usernamesiz"
    if not exists:
        role = "owner" if uid == OWNER_ID else "member"
        c.execute("INSERT INTO users (user_id, name, username, role, status, joined_at) VALUES (?, ?, ?, ?, 'active', ?)", (uid, name, username, role, now))
        conn.commit()
        await notify_owner(f"🆕 <b>Yangi a'zo katalogga qo'shildi!</b>\n👤 Ismi: {name} ({u_tag})\n🆔 ID: <code>{uid}</code>")
    elif exists["status"] == "left":
        c.execute("UPDATE users SET status = 'active', name = ?, username = ?, joined_at = ? WHERE user_id = ?", (name, username, now, uid))
        conn.commit()
        await notify_owner(f"🔄 <b>Oldin chiqib ketgan a'zo qayta qo'shildi!</b>\n👤 Ismi: {name} ({u_tag})\n🆔 ID: <code>{uid}</code>")
    conn.close()
    return JSONResponse({"ok": True})

@app.post("/api/leave")
async def api_leave(request: Request):
    data = await request.json()
    uid = int(data.get("user_id") or 0)
    if uid == OWNER_ID or uid == 0:
        return JSONResponse({"ok": False})
    conn = get_db()
    c = conn.cursor()
    u = c.execute("SELECT * FROM users WHERE user_id = ?", (uid,)).fetchone()
    if u and u["status"] == "active":
        c.execute("UPDATE users SET status = 'left', role = 'member' WHERE user_id = ?", (uid,))
        conn.commit()
        await notify_owner(f"🚪 <b>A'zo katalogdan chiqib ketdi:</b>\n👤 Ismi: {u['name']}\n🆔 ID: <code>{uid}</code>")
    conn.close()
    return JSONResponse({"ok": True})

@app.post("/api/topic/create")
async def create_topic(user_id: int = Form(...), category: str = Form(...), title: str = Form(...), genres: str = Form(...), desc: str = Form(""), cover: UploadFile = File(None)):
    conn = get_db()
    c = conn.cursor()
    u = c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    role = "owner" if user_id == OWNER_ID else (u["role"] if u and u["status"] == "active" else "member")
    if role not in ("owner", "admin"):
        conn.close()
        return JSONResponse({"ok": False, "error": "Ruxsat yo'q!"})
    cover_url = "https://unsplash.com"
    if cover and cover.filename:
        ext = os.path.splitext(cover.filename)[1] or ".jpg"
        fname = f"cover_{int(time.time()*1000)}{ext}"
        with open(os.path.join("uploads", fname), "wb") as f:
            f.write(await cover.read())
        cover_url = f"/uploads/{fname}"
    genre_list = [g.strip() for g in genres.split(",") if g.strip()]
    c.execute("INSERT INTO topics (category, title, genres, cover_url, desc, is_closed, created_by) VALUES (?, ?, ?, ?, ?, 0, ?)", (category, title, json.dumps(genre_list), cover_url, desc, user_id))
    topic_id = c.lastrowid
    conn.commit()
    conn.close()
    if user_id != OWNER_ID:
        actor = u["name"] if u else str(user_id)
        await notify_owner(f"🛡 <b>Admin yangi mavzu ochdi:</b>\n📌 Bo'lim: {category}\n🎬 Nomi: <b>{title}</b>\n👤 Kim: {actor}")
    return JSONResponse({"ok": True, "topic_id": topic_id})

@app.post("/api/episode/add")
async def add_episode(user_id: int = Form(...), topic_id: int = Form(...), name: str = Form(...), link_url: str = Form(""), media_file: UploadFile = File(None)):
    conn = get_db()
    c = conn.cursor()
    u = c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    role = "owner" if user_id == OWNER_ID else (u["role"] if u and u["status"] == "active" else "member")
    topic = c.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
    if not topic or role not in ("owner", "admin"):
        conn.close()
        return JSONResponse({"ok": False, "error": "Ruxsat yo'q!"})
    if role == "admin" and topic["is_closed"] == 1:
        conn.close()
        return JSONResponse({"ok": False, "error": "Yopilgan mavzuni faqat Ega o'zgartira oladi!"})
    final_url = link_url.strip()



