
import os
import requests
from flask import Flask, request, jsonify, abort

app = Flask(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
WEBHOOK_URL = os.environ.get("WEBHOOK_URL") or os.environ.get("RENDER_EXTERNAL_URL")

API = f"https://api.telegram.org/bot{BOT_TOKEN}/"

def send_message(chat_id, text):
    requests.post(
        API + "sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15
    ).raise_for_status()

@app.get("/")
def home():
    return "HORINEX.UZ BOT IS LIVE!"

@app.post("/webhook")
def webhook():
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        abort(403)

    update = request.get_json(silent=True) or {}
    message = update.get("message") or {}
    text = message.get("text", "")
    chat = message.get("chat", {})

    if text == "/start" and chat.get("id"):
        send_message(
            chat["id"],
            "Salom! HORINEX.UZ botiga xush kelibsiz! ❤️"
        )

    return jsonify(ok=True)

if WEBHOOK_URL:
    response = requests.post(
        API + "setWebhook",
        json={
            "url": WEBHOOK_URL.rstrip("/") + "/webhook",
            "secret_token": WEBHOOK_SECRET
        },
        timeout=20
    )
    response.raise_for_status()
    print("HORINEX.UZ webhook ulandi!")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
