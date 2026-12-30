import os, time, random, sqlite3, io, wave, struct, math
from flask import Flask, request, jsonify, render_template, Response
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, ReplyKeyboardMarkup

BOT_TOKEN = os.environ.get("9170977297:AAFoxNttnjvyfcTg3-WWLIXaqDscUZ7gw5I")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://onrender.com").rstrip("/")
ADMIN_ID = 7817612051

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)

def db():
    c = sqlite3.connect("bingo.db", check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS users(uid INTEGER PRIMARY KEY, name TEXT, bal INTEGER DEFAULT 20, ref INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS deps(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, amt INTEGER, ref TEXT, st TEXT DEFAULT 'pending')")
    c.execute("CREATE TABLE IF NOT EXISTS wds(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, acc TEXT, amt INTEGER, st TEXT DEFAULT 'pending')")
    c.execute("CREATE TABLE IF NOT EXISTS hist(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, room INTEGER, res TEXT, amt INTEGER)")

rooms = {b: {"status": "waiting", "countdown": 120, "called": [], "taken": [], "owners": {}, "winner": None, "prize": 0, "pool": 0, "tick": time.time()} for b in (10, 20, 50, 100)}
shared = {"notice": "እንኳን ወደ ሳቅ በተራ ቢንጎ በደህና መጡ!", "bot_user": "kifta_bingo_2026_bot", "winners": []}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/sound.wav")
def sound_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        frames = b"".join(struct.pack("<h", int(22000 * math.sin(2 * math.pi * (880 if i < 2000 else 1175) * i / 16000))) for i in range(4500))
        w.writeframes(frames)
    return Response(buf.getvalue(), mimetype="audio/wav")

@app.route("/api/state")
def get_state():
    b = int(request.args.get("bet", 10))
    if b not in rooms: b = 10
    r = rooms[b]
    now = time.time()
    el = int(now - r["tick"])
    if r["status"] == "waiting" and el >= 1:
        r["tick"] = now
        if r["countdown"] > el: r["countdown"] -= el
        else:
            r["countdown"] = 0
            if r["taken"]: r["status"] = "playing"
    elif r["status"] == "playing" and el >= 4:
        r["tick"] = now
        rem = [n for n in range(1, 76) if n not in r["called"]]
        if rem: r["called"].append(random.choice(rem))
        else: r["status"] = "ended"
    elif r["status"] == "ended" and el >= 10:
        r.update({"status": "waiting", "countdown": 120, "called": [], "taken": [], "owners": {}, "winner": None, "prize": 0, "pool": 0, "tick": now})
    data = {k: v for k, v in r.items() if k not in ("owners", "tick")}
    data.update(shared)
    return jsonify(data)

@app.route("/api/user", methods=["POST"])
def user_api():
    d = request.json or {}
    uid, name, ref = int(d.get("uid", 0)), d.get("name", "ተጫዋች"), int(d.get("ref", 0))
    c = db()
    u = c.execute("SELECT * FROM users WHERE uid=?", (uid,)).fetchone()
    if not u:
        c.execute("INSERT INTO users(uid, name, bal, ref) VALUES(?,?,20,?)", (uid, name, ref))
        if ref and ref != uid:
            c.execute("UPDATE users SET bal=bal+5 WHERE uid=?", (ref,))
        c.commit()
        u = c.execute("SELECT * FROM users WHERE uid=?", (uid,)).fetchone()
    elif name != "ተጫዋች" and u["name"] != name:
        c.execute("UPDATE users SET name=? WHERE uid=?", (name, uid))
        c.commit()
    hs = [dict(x) for x in c.execute("SELECT room, res, amt FROM hist WHERE uid=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall()]
    c.close()
    return jsonify({"bal": u["bal"], "admin": uid == ADMIN_ID, "bot": shared["bot_user"], "hist": hs})

@app.route("/api/buy", methods=["POST"])
def buy_api():
    d = request.json or {}
    uid, num, b = int(d["uid"]), int(d["num"]), int(d.get("bet", 10))
    r = rooms[b]
    if num in r["taken"]: return jsonify({"ok": False, "msg": "ይህ ካርቴላ ተይዟል!"})
    c = db()
    u = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not u or u["bal"] < b:
        c.close()
        return jsonify({"ok": False, "msg": "በቂ ሂሳብ የለዎትም!"})
    c.execute("UPDATE users SET bal=bal-? WHERE uid=?", (b, uid))
    c.execute("INSERT INTO hist(uid, room, res, amt) VALUES(?,?,?,?)", (uid, b, f"ካርቴላ #{num}", -b))
    c.commit()
    nb = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()["bal"]
    c.close()
    r["taken"].append(num)
    r["owners"][num] = uid
    r["pool"] += b
    r["prize"] = int(r["pool"] * 0.8)
    if r["countdown"] == 0 and r["status"] == "waiting":
        r["status"] = "playing"; r["tick"] = time.time()
    return jsonify({"ok": True, "bal": nb})

@app.route("/api/win", methods=["POST"])
def win_api():
    d = request.json or {}
    uid, name, b = int(d["uid"]), d.get("name", "ተጫዋች"), int(d.get("bet", 10))
    r = rooms[b]
    if r["winner"] or r["status"] != "playing": return jsonify({"ok": False, "msg": "ጨዋታው አልተጀመረም ወይም ተጠናቋል!"})
    prize = r["prize"]
    r["winner"] = name
    r["status"] = "ended"
    r["tick"] = time.time()
    shared["winners"].insert(0, f"🏆 {name} ({b} ብር ክፍል) - {prize} ብር አሸነፈ!")
    shared["winners"] = shared["winners"][:5]
    c = db()
    c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (prize, uid))
    c.execute("INSERT INTO hist(uid, room, res, amt) VALUES(?,?,?,?)", (uid, b, "አሸናፊ 🏆", prize))
    c.commit()
    nb = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()["bal"]
    c.close()
    return jsonify({"ok": True, "bal": nb, "prize": prize})

@app.route("/api/deposit", methods=["POST"])
def dep_api():
    d = request.json or {}
    c = db()
    c.execute("INSERT INTO deps(uid, name, method, amt, ref) VALUES(?,?,?,?,?)", (int(d["uid"]), d["name"], d["method"], int(d["amt"]), d["ref"]))
    c.commit(); c.close()
    try: bot.send_message(ADMIN_ID, f"💰 አዲስ Deposit:\nስም: {d['name']} ({d['uid']})\nዘዴ: {d['method']}\nመጠን: {d['amt']} ብር\nRef: {d['ref']}")
    except: pass
    return jsonify({"ok": True, "msg": "ደረሰኝዎ ተልኳል! Admin ሲያጸድቀው ሂሳብዎ ይጨመራል።"})

@app.route("/api/withdraw", methods=["POST"])
def wd_api():
    d = request.json or {}
    uid, amt = int(d["uid"]), int(d["amt"])
    c = db()
    u = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not u or u["bal"] < amt:
        c.close(); return jsonify({"ok": False, "msg": "በቂ ሂሳብ የለዎትም!"})
    c.execute("UPDATE users SET bal=bal-? WHERE uid=?", (amt, uid))
    c.execute("INSERT INTO wds(uid, name, method, acc, amt) VALUES(?,?,?,?,?)", (uid, d["name"], d["method"], d["acc"], amt))
    c.commit()
    nb = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()["bal"]
    c.close()
    try: bot.send_message(ADMIN_ID, f"💸 Withdraw ጥያቄ:\nስም: {d['name']}\nዘዴ: {d['method']}\nአካውንት: {d['acc']}\nመጠን: {amt} ብር")
    except: pass
    return jsonify({"ok": True, "bal": nb, "msg": "የወጪ ጥያቄዎ ተልኳል! በጥቂት ደቂቃ ውስጥ ይላክልዎታል።"})

@app.route("/api/admin", methods=["POST"])
def admin_api():
    d = request.json or {}
    if int(d.get("uid", 0)) != ADMIN_ID: return jsonify({"ok": False})
    act, b = d.get("act"), int(d.get("bet", 10))
    c = db()
    if act == "load":
        deps = [dict(x) for x in c.execute("SELECT * FROM deps WHERE st='pending'").fetchall()]
        wds = [dict(x) for x in c.execute("SELECT * FROM wds WHERE st='pending'").fetchall()]
        usrs = [dict(x) for x in c.execute("SELECT uid, name, bal FROM users ORDER BY bal DESC LIMIT 50").fetchall()]
        c.close(); return jsonify({"ok": True, "deps": deps, "wds": wds, "usrs": usrs})
    elif act == "dep_ok":
        row = c.execute("SELECT * FROM deps WHERE id=?", (int(d["id"]),)).fetchone()
        if row and row["st"] == "pending":
            c.execute("UPDATE deps SET st='ok' WHERE id=?", (row["id"],))
            c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (row["amt"], row["uid"]))
            c.commit()
    elif act == "wd_ok":
        c.execute("UPDATE wds SET st='ok' WHERE id=?", (int(d["id"]),)); c.commit()
    elif act == "add_bal":
        c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (int(d.get("amt", 100)), int(d["target"]))); c.commit()
    elif act == "start":
        rooms[b]["status"] = "playing"; rooms[b]["tick"] = time.time()
    elif act == "reset":
        rooms[b].update({"status": "waiting", "countdown": 120, "called": [], "taken": [], "owners": {}, "winner": None, "prize": 0, "pool": 0, "tick": time.time()})
    elif act == "timer":
        rooms[b]["countdown"] = int(d.get("mins", 2)) * 60; rooms[b]["tick"] = time.time()
    elif act == "notice":
        shared["notice"] = d.get("msg", "")
    c.close()
    return jsonify({"ok": True, "msg": "ተሳክቷል!"})

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    bot.process_new_updates([telebot.types.Update.de_json(request.get_data().decode("utf-8"))])
    return "OK", 200

@bot.message_handler(commands=["start"])
def start(m):
    parts = m.text.split()
    ref = parts[1] if len(parts) > 1 and parts[1].isdigit() else "0"
    ik = InlineKeyboardMarkup(row_width=1)
    ik.add(
        InlineKeyboardButton("🎲 ቢንጎ ይጫወቱ (Play)", web_app=WebAppInfo(url=f"{WEBAPP_URL}?ref={ref}")),
        InlineKeyboardButton("📥 ገንዘብ አስገባ / 📤 አውጣ", web_app=WebAppInfo(url=f"{WEBAPP_URL}?ref={ref}&tab=wallet"))
    )
    rk = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    rk.add("💰 ዋሌት (Balance)", "👥 ሰው ጋብዝ (Invite)", "📖 የጨዋታ መመሪያ", "☎️ እገዛ / አስተያየት")
    bot.send_message(m.chat.id, "🎉 ወደ ሳቅ በተራ ቢንጎ እንኳን በደህና መጡ!\n\nከታች ያለውን ቢንጎ ይጫወቱ ቁልፍ ይጫኑ 👇", reply_markup=ik)
    bot.send_message(m.chat.id, "ሌሎች አገልግሎቶችን ከታች ካሉት ቁልፎች ይምረጡ 👇", reply_markup=rk)

@bot.message_handler(func=lambda m: True)
def menu_txt(m):
    uid, txt = m.chat.id, m.text or ""
    if "ዋሌት" in txt:
        c = db()
        row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
        c.close()
        b = row["bal"] if row else 20
        bot.send_message(uid, f"💰 የእርስዎ ቀሪ ሂሳብ (Balance): {b} ብር")
    elif "ሰው ጋብዝ" in txt:
        inv_link = "https:/" + "/t.me/" + shared["bot_user"] + "?start=" + str(uid)
        sh_url = "https:/" + "/t.me/share/url?url=" + inv_link
        mk = InlineKeyboardMarkup().add(InlineKeyboardButton("📤 ለጓደኛ አጋራ (Share Now)", url=sh_url))
        bot.send_message(uid, f"👥 ጓደኛ ይጋብዙና በእያንዳንዱ ሰው 5 ብር ያግኙ!\n\nይህንን ሊንክ ይላኩ ወይም Share Now ይጫኑ 👇\n\n{inv_link}", reply_markup=mk)
    elif "መመሪያ" in txt:
        bot.send_message(uid, "📖 የሳቅ በተራ ቢንጎ ህጎች፦\n\n1️⃣ ክፍል (10, 20, 50, 100 ብር) እና ካርቴላ (1–1000) ይምረጡ።\n2️⃣ 24ቱም ቁጥሮች ሲሞሉ (Full House) BINGO ይጫኑ።\n3️⃣ 80% ደራሽ ወዲያውኑ ወደ ዋሌትዎ ይገባል!")
    elif "እገዛ" in txt or "አስተያየት" in txt:
        bot.send_message(uid, "💬 የደንበኞች ድጋፍ እና አስተያየት፦\n\nማንኛውንም ጥያቄ፣ አስተያየት ወይም የክፍያ መረጃ ቀጥታ እዚህ ይጻፉና ይላኩ — ወዲያውኑ ለአስተዳዳሪው (Admin) ይደርሳል!")
    else:
        try: bot.send_message(ADMIN_ID, f"📩 የደንበኛ መልዕክት ({m.from_user.first_name} - {uid}):\n{txt}")
        except: pass
        bot.send_message(uid, "✅ መልዕክትዎ ለአስተዳዳሪው (Admin) ተልኳል! በቅርቡ ምላሽ ያገኛሉ።")

@app.route("/hook")
def hook():
    bot.remove_webhook()
    time.sleep(0.5)
    bot.set_webhook(url=f"{WEBAPP_URL}/{BOT_TOKEN}", allowed_updates=["message", "callback_query"])
    return "✅ Webhook ተስተካክሏል!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

