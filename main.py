import os
import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton

# ==================== SOZLAMALAR ====================
# DIQQAT: @BotFather dan olgan YANGI tokeningizni quyidagi qo'shtirnoq ichiga yozing:
BOT_TOKEN =    "9159574595:AAEemMoCrzRCEILpjAjhKgkllNIkZ7vAFzc"

OWNER_ID = 8862675929
WEBAPP_URL = "https://horinex-uz-catalog.onrender.com"
BAD_WORDS = ["18+", "porno", "sex", "xxx", "fahsh", "yalang'och", "erotika"]
# ====================================================

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# /start buyrug'i uchun javob (Katalog tugmasi bilan)
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛍 Katalogni ochish", web_app=WebAppInfo(url=WEBAPP_URL))]
    ])
    await message.answer(
        f"Assalomu alaykum, {message.from_user.full_name}!\n\n"
        "<b>Horinex.uz</b> katalogiga xush kelibsiz. Mahsulotlarni ko'rish uchun quyidagi tugmani bosing:",
        parse_mode="HTML",
        reply_markup=keyboard
    )

# Taqiqlangan so'zlarni avtomatik o'chirish filtri
@dp.message(F.text)
async def filter_bad_words(message: types.Message):
    text_lower = message.text.lower()
    if any(word in text_lower for word in BAD_WORDS):
        try:
            await message.delete()
            await message.answer("⚠️ Kechirasiz, taqiqlangan so'zlardan foydalanish mumkin emas!")
        except Exception:
            pass

# Bot va Veb-saytni bir vaqtda ishga tushirish mexanizmi
@asynccontextmanager
async def lifespan(app: FastAPI):
    await bot.delete_webhook(drop_pending_updates=True)
    polling_task = asyncio.create_task(dp.start_polling(bot))
    yield
    polling_task.cancel()
    await bot.session.close()

app = FastAPI(lifespan=lifespan)

# WebApp (Katalog sahifasi) ko'rinishi
@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <!DOCTYPE html>
    <html lang="uz">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Horinex.uz Katalog</title>
        <style>
            body { font-family: sans-serif; text-align: center; padding: 30px; background: #f4f4f9; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #2b5278; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Horinex.uz Katalog</h1>
            <p>Tizim muvaffaqiyatli ishga tushdi! Bu yerga mahsulotlar ro'yxati qo'shiladi.</p>
        </div>
    </body>
    </html>
    """

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
