
import os
import sqlite3
import random
import threading
import time
from flask import Flask, render_template, request, jsonify
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# 1. Configuration (Use Render Environment Variables or fallback)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9170977297:AAFoxNttnjvyfcTg3-WWLIXaqDscUZ7gw5I")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7817612051"))  # የአንተን Telegram ID እዚህ አስገባ
WEBAPP_URL = "https://onrender.com"
TELEBIRR_NO = "0930830854"       # <-- የራስህን ቴሌብር ቁጥር እዚህ አስገባ
CBE_ACCOUNT = "1000712181722"    # <-- የራስህን CBE አካውንት ቁጥር እዚህ አስገባ
bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)

# 2. Database Setup (SQLite)
def init_db():
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        balance INTEGER DEFAULT 100,
        cartela INTEGER DEFAULT NULL
    )''')
    conn.commit()
    conn.close()

init_db()

# 3. Global Game State (1-75 Bingo & Timer)
game_state = {
    "status": "waiting",  # waiting | playing
    "countdown": 120,
    "called_numbers": [],
    "taken_cartelas": [],
    "prize": 500
}

# Background Thread for Countdown & Number Calling
def game_loop():
    while True:
        time.sleep(1)
        if game_state["status"] == "waiting":
            if game_state["countdown"] > 0:
                game_state["countdown"] -= 1
            elif len(game_state["taken_cartelas"]) > 0:
                game_state["status"] = "playing"
        elif game_state["status"] == "playing":
            # Call a number every 4 seconds
            time.sleep(3)
            if len(game_state["called_numbers"]) < 75:
                remaining = [n for n in range(1, 76) if n not in game_state["called_numbers"]]
                if remaining:
                    game_state["called_numbers"].append(random.choice(remaining))

threading.Thread(target=game_loop, daemon=True).start()

# 4. WebApp Routes & APIs
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/user", methods=["POST"])
def get_or_create_user():
    data = request.json
    user_id = int(data.get("user_id", 0))
    name = data.get("name", "ተጫዋች")

    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT name, balance, cartela FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, name, balance) VALUES (?, ?, 100)", (user_id, name))
        conn.commit()
        user_data = {"name": name, "balance": 100, "cartela": None, "is_admin": user_id == ADMIN_ID}
    else:
        user_data = {"name": row[0], "balance": row[1], "cartela": row[2], "is_admin": user_id == ADMIN_ID}
    conn.close()
    return jsonify(user_data)

@app.route("/api/state", methods=["GET"])
def get_game_state():
    return jsonify(game_state)

@app.route("/api/buy_cartela", methods=["POST"])
def buy_cartela():
    data = request.json
    user_id = int(data.get("user_id", 0))
    cartela_num = int(data.get("cartela"))

    if cartela_num in game_state["taken_cartelas"]:
        return jsonify({"ok": False, "msg": "ይህ ካርቴላ ተይዟል!"})

    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row or row[0] < 10:
        conn.close()
        return jsonify({"ok": False, "msg": "በቂ ቀሪ ሂሳብ የለዎትም!"})

    new_balance = row[0] - 10
    c.execute("UPDATE users SET balance = ?, cartela = ? WHERE user_id = ?", (new_balance, cartela_num, user_id))
    conn.commit()
    conn.close()

    game_state["taken_cartelas"].append(cartela_num)
    return jsonify({"ok": True, "balance": new_balance, "cartela": cartela_num})

@app.route("/api/admin/action", methods=["POST"])
def admin_action():
    data = request.json
    if int(data.get("user_id", 0)) != ADMIN_ID:
        return jsonify({"ok": False, "msg": "ፈቃድ የለዎትም!"})

    action = data.get("action")
    if action == "start":
        game_state["status"] = "playing"
    elif action == "reset":
        game_state["status"] = "waiting"
        game_state["countdown"] = 120
        game_state["called_numbers"] = []
        game_state["taken_cartelas"] = []
    elif action == "timer":
        mins = int(data.get("minutes", 2))
        game_state["countdown"] = mins * 60

    return jsonify({"ok": True})

@app.route("/api/admin/players", methods=["GET"])
def admin_players():
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT user_id, name, balance, cartela FROM users")
    players = [{"id": r[0], "name": r[1], "balance": r[2], "cartela": r[3]} for r in c.fetchall()]
    conn.close()
    return jsonify({"players": players})

# 5. Telegram Webhook & Commands
@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    json_str = request.get_data().decode("UTF-8")
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return "OK", 200

@bot.message_handler(commands=["start"])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    web_app_btn = InlineKeyboardButton(
        text="🎉 ሳቅ በተራ ቢንጎ ክፈት",
        web_app=WebAppInfo(url=WEBAPP_URL)
    )
    markup.add(web_app_btn)
    bot.send_message(
        message.chat.id,
        f"ሰላም {message.from_user.first_name}! 👋\n\nወደ **ሳቅ በተራ ቢንጎ** እንኳን በደህና መጡ!\nካርቴላ ለመምረጥ እና ጨዋታውን ለመጀመር ከታች ያለውን ቁልፍ ይጫኑ 👇",
        parse_mode="Markdown",
        reply_markup=markup
    )

# Set Webhook on Startup
with app.app_context():
    try:
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(url=f"{WEBAPP_URL}/{BOT_TOKEN}")
    except Exception as e:
        print("Webhook setup error:", e)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
