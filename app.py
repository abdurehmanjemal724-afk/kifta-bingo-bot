import os, sqlite3, random, threading, time
from flask import Flask, request, jsonify, render_template
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7817612051"))
WEBAPP_URL = "https://onrender.com"

app = Flask(__name__)
bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

def db():
    conn = sqlite3.connect("sak_betera.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users (uid INTEGER PRIMARY KEY, name TEXT, bal INTEGER DEFAULT 20)")
    conn.execute("CREATE TABLE IF NOT EXISTS deps (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, amt INTEGER, ref TEXT, st TEXT DEFAULT 'pending')")
    conn.execute("CREATE TABLE IF NOT EXISTS wds (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, acc TEXT, amt INTEGER, st TEXT DEFAULT 'pending')")
    conn.commit()
    return conn

db().close()

state = {"status": "waiting", "countdown": 120, "called": [], "taken": [], "winner": None, "prize": 0, "pool": 0, "notice": "እንኳን ወደ ሳቅ በተራ ቢንጎ በደህና መጡ!"}

def loop():
    t = 0
    while True:
        time.sleep(1)
        if state["status"] == "waiting":
            if state["countdown"] > 0: state["countdown"] -= 1
            elif state["taken"]: state["status"] = "playing"
        elif state["status"] == "playing":
            t += 1
            if t >= 4:
                t = 0
                rem = [n for n in range(1, 76) if n not in state["called"]]
                if rem: state["called"].append(random.choice(rem))
                else: state["status"] = "ended"

threading.Thread(target=loop, daemon=True).start()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/state")
def get_state():
    return jsonify(state)

@app.route("/api/user", methods=["POST"])
def user_info():
    d = request.json
    uid, name = int(d.get("uid", 0)), d.get("name", "ተጫዋች")
    c = db()
    row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not row:
        c.execute("INSERT INTO users VALUES (?, ?, 20)", (uid, name))
        c.commit()
        bal = 20
    else: bal = row[0]
    c.close()
    return jsonify({"bal": bal, "admin": uid == ADMIN_ID})

@app.route("/api/buy", methods=["POST"])
def buy():
    d = request.json
    uid, num, bet = int(d["uid"]), int(d["num"]), int(d.get("bet", 10))
    if num in state["taken"]: return jsonify({"ok": False, "msg": "ይህ ካርቴላ ተይዟል!"})
    c = db()
    row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not row or row[0] < bet:
        c.close()
        return jsonify({"ok": False, "msg": "በቂ ሂሳብ የለዎትም!"})
    nb = row[0] - bet
    c.execute("UPDATE users SET bal=? WHERE uid=?", (nb, uid))
    c.commit()
    c.close()
    state["taken"].append(num)
    state["pool"] += bet
    state["prize"] = int(state["pool"] * 0.80)
    return jsonify({"ok": True, "bal": nb})

@app.route("/api/deposit", methods=["POST"])
def deposit():
    d = request.json
    c = db()
    c.execute("INSERT INTO deps (uid, name, method, amt, ref) VALUES (?,?,?,?,?)", (int(d["uid"]), d["name"], d["method"], int(d["amt"]), d["ref"]))
    c.commit()
    c.close()
    try: bot.send_message(ADMIN_ID, f"💰 Deposit: {d['name']} | {d['method']} | {d['amt']} ብር | Ref: {d['ref']}")
    except: pass
    return jsonify({"msg": "✅ ደረሰኝዎ ተልኳል!"})

@app.route("/api/withdraw", methods=["POST"])
def withdraw():
    d = request.json
    uid, amt = int(d["uid"]), int(d["amt"])
    c = db()
    row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not row or row[0] < amt or amt < 50:
        c.close()
        return jsonify({"ok": False, "msg": "በቂ ሂሳብ የለም (ዝቅተኛው 50 ብር)!"})
    nb = row[0] - amt
    c.execute("UPDATE users SET bal=? WHERE uid=?", (nb, uid))
    c.execute("INSERT INTO wds (uid, name, method, acc, amt) VALUES (?,?,?,?,?)", (uid, d["name"], d["method"], d["acc"], amt))
    c.commit()
    c.close()
    try: bot.send_message(ADMIN_ID, f"💸 Withdraw: {d['name']} | {d['method']} | {d['acc']} | {amt} ብር")
    except: pass
    return jsonify({"ok": True, "bal": nb, "msg": "✅ የወጪ ጥያቄዎ ተልኳል!"})

@app.route("/api/win", methods=["POST"])
def win():
    d = request.json
    if state["winner"]: return jsonify({"ok": False, "msg": f"በ {state['winner']} ተሸንፏል!"})
    state["winner"], state["status"] = d["name"], "ended"
    c = db()
    c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (state["prize"], int(d["uid"])))
    c.commit()
    nb = c.execute("SELECT bal FROM users WHERE uid=?", (int(d["uid"]),)).fetchone()[0]
    c.close()
    return jsonify({"ok": True, "bal": nb, "prize": state["prize"]})

@app.route("/api/admin", methods=["POST"])
def admin_api():
    d = request.json
    if int(d.get("uid", 0)) != ADMIN_ID: return jsonify({"ok": False, "msg": "ፈቃድ የለዎትም!"})
    act = d.get("act")
    c = db()
    if act == "load":
        deps = [dict(zip(["id","name","method","amt","ref"], r)) for r in c.execute("SELECT id,name,method,amt,ref FROM deps WHERE st='pending'")]
        wds = [dict(zip(["id","name","method","acc","amt"], r)) for r in c.execute("SELECT id,name,method,acc,amt FROM wds WHERE st='pending'")]
        usrs = [dict(zip(["uid","name","bal"], r)) for r in c.execute("SELECT uid,name,bal FROM users")]
        c.close()
        return jsonify({"ok": True, "deps": deps, "wds": wds, "usrs": usrs})
    elif act == "dep_ok":
        row = c.execute("SELECT uid, amt FROM deps WHERE id=? AND st='pending'", (int(d["id"]),)).fetchone()
        if row:
            c.execute("UPDATE deps SET st='approved' WHERE id=?", (int(d["id"]),))
            c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (row[1], row[0]))
            c.commit()
    elif act == "wd_ok":
        c.execute("UPDATE wds SET st='paid' WHERE id=?", (int(d["id"]),))
        c.commit()
    elif act == "start": state["status"] = "playing"
    elif act == "reset": state.update({"status": "waiting", "countdown": 120, "called": [], "taken": [], "winner": None, "prize": 0, "pool": 0})
    elif act == "timer": state["countdown"] = int(d.get("mins", 2)) * 60
    elif act == "notice": state["notice"] = d.get("msg", "")
    c.close()
    return jsonify({"ok": True, "msg": "✅ ተከናውኗል!"})

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    bot.process_new_updates([telebot.types.Update.de_json(request.get_data().decode("UTF-8"))])
    return "OK", 200

@bot.message_handler(commands=["start"])
def start(m):
    mk = InlineKeyboardMarkup().add(InlineKeyboardButton("🎉 ሳቅ በተራ ቢንጎ ክፈት", web_app=WebAppInfo(url=WEBAPP_URL)))
    bot.send_message(m.chat.id, "ወደ **ሳቅ በተራ ቢንጎ** እንኳን በደህና መጡ! 👇", parse_mode="Markdown", reply_markup=mk)

with app.app_context():
    try:
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(url=f"{WEBAPP_URL}/{BOT_TOKEN}")
    except: pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
