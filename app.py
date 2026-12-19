import os
import random
import sqlite3
from flask import Flask, request
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup

# ==========================================
# 1. የእርስዎን መረጃዎች እዚህ ያስገቡ (CONFIG)
# ==========================================
API_TOKEN = "9170977297:AAFoxNttnjvyfcTg3-WWLIXaqDscUZ7gw5I"
ADMIN_ID = 7817622051

TELEBIRR_PHONE = "0930830854"
TELEBIRR_NAME = "Abdurahman Jemal"

CBE_ACCOUNT = "1000712181722"
CBE_NAME = "Abdurahman Jemal"

CARTELA_PRICE = 10
# ==========================================

bot = telebot.TeleBot(API_TOKEN, threaded=False)
app = Flask(__name__)

user_deposit_method = {}

def init_db():
    conn = sqlite3.connect('kifta_bingo.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (user_id INTEGER PRIMARY KEY, full_name TEXT, balance REAL DEFAULT 0.0)''')
    conn.commit()
    conn.close()

init_db()

def get_balance(user_id):
    conn = sqlite3.connect('kifta_bingo.db')
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0.0

def update_balance(user_id, amount, full_name="Player"):
    conn = sqlite3.connect('kifta_bingo.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, full_name, balance) VALUES (?, ?, 0.0)", (user_id, full_name))
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def generate_bingo_card():
    cols = {
        'B': random.sample(range(1, 16), 5),
        'I': random.sample(range(16, 31), 5),
        'N': random.sample(range(31, 46), 5),
        'G': random.sample(range(46, 61), 5),
        'O': random.sample(range(61, 76), 5),
    }
    cols['N'][2] = "FREE"
    
    card = "🎱 **KIFTA BINGO ካርቴላ** 🎱\n\n"
    card += "`  B  |  I  |  N  |  G  |  O  `\n"
    card += "`-----+-----+-----+-----+-----`\n"
    for r in range(5):
        row_str = ""
        for col_name in ['B', 'I', 'N', 'G', 'O']:
            val = str(cols[col_name][r])
            row_str += f"{val.center(5)}|"
        card += f"`{row_str[:-1]}`\n"
    return card

def main_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("🎱 ካርቴላ ግዛ (Buy Cartela)", "💰 ቀሪ ሂሳብ (Balance)")
    markup.row("💳 ገንዘብ አስገባ (Deposit)")
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    name = message.from_user.first_name
    update_balance(user_id, 0.0, name)
    bot.send_message(
        user_id,
        f"እንኳን ወደ KIFTA BINGO በደህና መጡ {name}!\n\n"
        f"የአንድ ካርቴላ ዋጋ: **{CARTELA_PRICE} ብር** ነው።\n"
        "ለመጫወት መጀመሪያ ሂሳብዎን ይሙሉ።",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(func=lambda m: m.text == "💰 ቀሪ ሂሳብ (Balance)")
def check_balance(message):
    bal = get_balance(message.from_user.id)
    bot.send_message(message.chat.id, f"💳 የእርስዎ ቀሪ ሂሳብ: **{bal} ብር** ነው።", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "💳 ገንዘብ አስገባ (Deposit)")
def deposit_options(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📱 በቴሌብር (Telebirr)", callback_data="dep_telebirr"))
    markup.add(InlineKeyboardButton("🏦 በንግድ ባንክ (CBE)", callback_data="dep_cbe"))
    bot.send_message(message.chat.id, "ገንዘብ ማስገባት የሚፈልጉትን መንገድ ይምረጡ፦", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data in ["dep_telebirr", "dep_cbe"])
def show_payment_details(call):
    user_id = call.from_user.id
    if call.data == "dep_telebirr":
        user_deposit_method[user_id] = "Telebirr (ቴሌብር)"
        text = (
            "📱 **በቴሌብር ገንዘብ ለማስገባት፦**\n\n"
            f"📞 ስልክ ቁጥር: `{TELEBIRR_PHONE}`\n"
            f"👤 ስም: **{TELEBIRR_NAME}**\n\n"
            "ገንዘቡን ከላኩ በኋላ **የደረሰኙን ፎቶ (Screenshot)** እዚህ ይላኩ።"
        )
    else:
        user_deposit_method[user_id] = "CBE (ንግድ ባንክ)"
        text = (
            "🏦 **በኢትዮጵያ ንግድ ባንክ (CBE) ገንዘብ ለማስገባት፦**\n\n"
            f"🔢 አካውንት ቁጥር: `{CBE_ACCOUNT}`\n"
            f"👤 ስም: **{CBE_NAME}**\n\n"
            "ገንዘቡን ከላኩ በኋላ **የደረሰኙን ፎቶ (Screenshot)** እዚህ ይላኩ።"
        )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown")

@bot.message_handler(content_types=['photo'])
def handle_receipt(message):
    user_id = message.from_user.id
    name = message.from_user.first_name
    method = user_deposit_method.get(user_id, "ያልተለየ (Telebirr/CBE)")
    photo_id = message.photo[-1].file_id

    bot.send_message(user_id, "✅ ደረሰኝዎ ደርሶናል! አስተዳዳሪው እንዳረጋገጠው ሂሳብዎ ይሞላል።")

    admin_markup = InlineKeyboardMarkup()
    admin_markup.row(
        InlineKeyboardButton("✅ 10 ብር", callback_data=f"app_{user_id}_10"),
        InlineKeyboardButton("✅ 20 ብር", callback_data=f"app_{user_id}_20")
    )
    admin_markup.row(
        InlineKeyboardButton("✅ 50 ብር", callback_data=f"app_{user_id}_50"),
        InlineKeyboardButton("✅ 100 ብር", callback_data=f"app_{user_id}_100")
    )
    admin_markup.add(InlineKeyboardButton("❌ ውድቅ አድርግ (Reject)", callback_data=f"rej_{user_id}"))

    caption = (
        f"🔔 **አዲስ የክፍያ ደረሰኝ!**\n"
        f"👤 ተጫዋች: {name} (`{user_id}`)\n"
        f"💳 መንገድ: **{method}**\n\n"
        "የገባውን የብር መጠን ከስር ይምረጡ፦"
    )
    bot.send_photo(ADMIN_ID, photo_id, caption=caption, parse_mode="Markdown", reply_markup=admin_markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith(("app_", "rej_")))
def admin_decision(call):
    if call.from_user.id != ADMIN_ID:
        return

    data = call.data.split("_")
    action = data[0]
    target_user_id = int(data[1])

    if action == "app":
        amount = float(data[2])
        update_balance(target_user_id, amount)
        new_bal = get_balance(target_user_id)
        bot.edit_message_caption(f"✅ **{amount} ብር** ለተጫዋች `{target_user_id}` ጸድቋል።", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        bot.send_message(target_user_id, f"🎉 እንኳን ደስ አለዎት! **{amount} ብር** ሂሳብዎ ውስጥ ገብቷል።\n💰 አዲስ ቀሪ ሂሳብ: **{new_bal} ብር**", parse_mode="Markdown")
    else:
        bot.edit_message_caption(f"❌ የ `{target_user_id}` ደረሰኝ ውድቅ ተደርጓል።", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
        bot.send_message(target_user_id, "❌ የላኩት የክፍያ ደረሰኝ ተቀባይነት አላገኘም። እባክዎ ትክክለኛ ደረሰኝ ይላኩ።")

@bot.message_handler(func=lambda m: m.text == "🎱 ካርቴላ ግዛ (Buy Cartela)")
def buy_cartela(message):
    user_id = message.from_user.id
    bal = get_balance(user_id)
    if bal < CARTELA_PRICE:
        bot.send_message(user_id, f"⚠️ በቂ ሂሳብ የለዎትም! ካርቴላ ለመግዛት ቢያንስ **{CARTELA_PRICE} ብር** ያስፈልጋል።\nቀሪ ሂሳብዎ: {bal} ብር", parse_mode="Markdown")
        return

    update_balance(user_id, -CARTELA_PRICE)
    card = generate_bingo_card()
    bot.send_message(user_id, f"✅ **{CARTELA_PRICE} ብር** ተቀንሶ ካርቴላ ተሰጥቶዎታል!\n\n{card}", parse_mode="Markdown")

@app.route('/' + API_TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route("/")
def webhook():
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    if render_url:
        bot.remove_webhook()
        bot.set_webhook(url=f"{render_url}/{API_TOKEN}")
        return "KIFTA BINGO Bot is Running on Render!", 200
    return "Waiting for Render URL...", 200
