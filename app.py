import os, sqlite3, random, threading, time
from flask import Flask, request, jsonify, render_template
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7817612051"))
WEBAPP_URL = "https://kifta-bingo-bot.onrender.com"

app = Flask(__name__)
bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

def db():
    conn = sqlite3.connect("sak_betera.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users (uid INTEGER PRIMARY KEY, name TEXT, bal INTEGER DEFAULT 20, ref_by INTEGER DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS deps (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, amt INTEGER, ref TEXT, st TEXT DEFAULT 'pending')")
    conn.execute("CREATE TABLE IF NOT EXISTS wds (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, name TEXT, method TEXT, acc TEXT, amt INTEGER, st TEXT DEFAULT 'pending')")
    conn.execute("CREATE TABLE IF NOT EXISTS hist (id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, room INTEGER, res TEXT, amt INTEGER)")
    conn.commit()
    return conn

db().close()

rooms = {b: {"status": "waiting", "countdown": 120, "called": [], "taken": [], "winner": None, "prize": 0, "pool": 0} for b in (10, 20, 50, 100)}
shared = {"notice": "እንኳን ወደ ሳቅ በተራ ቢንጎ በደህና መጡ!", "bot_user": "kifta_bingo_2026_bot"}

def loop():
    t = 0
    while True:
        time.sleep(1)
        t += 1
        for b, r in rooms.items():
            if r["status"] == "waiting":
                if r["countdown"] > 0: r["countdown"] -= 1
                elif r["taken"]: r["status"] = "playing"
            elif r["status"] == "playing" and t % 4 == 0:
                rem = [n for n in range(1, 76) if n not in r["called"]]
                if rem: r["called"].append(random.choice(rem))
                else: r["status"] = "ended"

threading.Thread(target=loop, daemon=True).start()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/state")
def get_state():
    b = int(request.args.get("bet", 10))
    if b not in rooms: b = 10
    data = dict(rooms[b])
    data.update(shared)
    return jsonify(data)

@app.route("/api/user", methods=["POST"])
def user_info():
    d = request.json
    uid, name, ref = int(d.get("uid", 0)), d.get("name", "ተጫዋች"), int(d.get("ref", 0))
    c = db()
    row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not row:
        c.execute("INSERT INTO users VALUES (?, ?, 20, ?)", (uid, name, ref))
        if ref and ref != uid:
            c.execute("UPDATE users SET bal=bal+5 WHERE uid=?", (ref,))
        c.commit()
        bal = 20
    else: bal = row[0]
    hs = [dict(zip(["room","res","amt"], r)) for r in c.execute("SELECT room,res,amt FROM hist WHERE uid=? ORDER BY id DESC LIMIT 15", (uid,))]
    c.close()
    return jsonify({"bal": bal, "admin": uid == ADMIN_ID, "hist": hs, "bot": shared["bot_user"]})

@app.route("/api/buy", methods=["POST"])
def buy():
    d = request.json
    uid, num, b = int(d["uid"]), int(d["num"]), int(d.get("bet", 10))
    r = rooms[b]
    if num in r["taken"]: return jsonify({"ok": False, "msg": "ይህ ካርቴላ ተይዟል!"})
    c = db()
    row = c.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
    if not row or row[0] < b:
        c.close()
        return jsonify({"ok": False, "msg": "በቂ ሂሳብ የለዎትም!"})
    nb = row[0] - b
    c.execute("UPDATE users SET bal=? WHERE uid=?", (nb, uid))
    c.execute("INSERT INTO hist (uid, room, res, amt) VALUES (?, ?, 'ተጫውቷል', ?)", (uid, b, -b))
    c.commit()
    c.close()
    r["taken"].append(num)
    r["pool"] += b
    r["prize"] = int(r["pool"] * 0.80)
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
    b = int(d.get("bet", 10))
    r = rooms[b]
    if r["winner"]: return jsonify({"ok": False, "msg": f"በ {r['winner']} ተሸንፏል!"})
    r["winner"], r["status"] = d["name"], "ended"
    c = db()
    c.execute("UPDATE users SET bal=bal+? WHERE uid=?", (r["prize"], int(d["uid"])))
    c.execute("INSERT INTO hist (uid, room, res, amt) VALUES (?, ?, '🏆 አሸንፏል', ?)", (int(d["uid"]), b, r["prize"]))
    c.commit()
    nb = c.execute("SELECT bal FROM users WHERE uid=?", (int(d["uid"]),)).fetchone()[0]
    c.close()
    return jsonify({"ok": True, "bal": nb, "prize": r["prize"]})

@app.route("/api/admin", methods=["POST"])
def admin_api():
    d = request.json
    if int(d.get("uid", 0)) != ADMIN_ID: return jsonify({"ok": False})
    act, b = d.get("act"), int(d.get("bet", 10))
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
    elif act == "start": rooms[b]["status"] = "playing"
    elif act == "reset": rooms[b].update({"status": "waiting", "countdown": 120, "called": [], "taken": [], "winner": None, "prize": 0, "pool": 0})
    elif act == "timer": rooms[b]["countdown"] = int(d.get("mins", 2)) * 60
    elif act == "notice": shared["notice"] = d.get("msg", "")
    elif act == "bot_user": shared["bot_user"] = d.get("msg", "").replace("@", "")
    c.close()
    return jsonify({"ok": True, "msg": "✅ ተከናውኗል!"})

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    bot.process_new_updates([telebot.types.Update.de_json(request.get_data().decode("UTF-8"))])
    return "OK", 200

@bot.message_handler(commands=["start"])
def start(m):
    parts = m.text.split()
    ref = parts[1] if len(parts) > 1 and parts[1].isdigit() else "0"
    b_link = "https:/" + "/t.me/" + shared["bot_user"]
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(
        InlineKeyboardButton("🎲 ቢንጎ ይጫወቱ (Play)", web_app=WebAppInfo(url=f"{WEBAPP_URL}?ref={ref}")),
        InlineKeyboardButton("💰 ዋሌት (Balance)", callback_data="bal"),
        InlineKeyboardButton("📥 ገንዘብ አስገባ (Deposit)", web_app=WebAppInfo(url=f"{WEBAPP_URL}?ref={ref}&tab=wallet")),
        InlineKeyboardButton("📤 ገንዘብ አውጣ (Withdraw)", web_app=WebAppInfo(url=f"{WEBAPP_URL}?ref={ref}&tab=wallet")),
        InlineKeyboardButton("👥 ሰው ጋብዝ (Invite)", callback_data="inv"),
        InlineKeyboardButton("📖 የጨዋታ መመሪያ (Rules)", callback_data="rules"),
        InlineKeyboardButton("☎️ እገዛ / ቻናል (Support)", url=b_link)
    )
    bot.send_message(m.chat.id, "🎉 ወደ **ሳቅ በተራ ቢንጎ** እንኳን በደህና መጡ!\n\nከታች ካሉት አማራጮች አንዱን ይምረጡ 👇", parse_mode="Markdown", reply_markup=mk)

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid = c.from_user.id
    if c.data == "bal":
        con = db()
        row = con.execute("SELECT bal FROM users WHERE uid=?", (uid,)).fetchone()
        con.close()
        b = row[0] if row else 20
        bot.answer_callback_query(c.id)
        bot.send_message(c.message.chat.id, f"💰 የእርስዎ ቀሪ ሂሳብ (Balance): **{b} ብር**", parse_mode="Markdown")
            elif c.data == "inv":
        bot.answer_callback_query(c.id)
        inv_link = "https:/" + "/t.me/" + shared["bot_user"] + "?start=" + str(uid)
        sh_txt = f"🎉 ወደ ሳቅ በተራ ቢንጎ ይቀላቀሉ! 20 ብር ነጻ ቦነስ ያግኙ 👇\n{inv_link}"
        sh_mk = InlineKeyboardMarkup().add(InlineKeyboardButton("📤 ለጓደኛ አጋራ (Share Now)", switch_inline_query=sh_txt))
        bot.send_message(c.message.chat.id, f"👥 **ጓደኛ ይጋብዙና በእያንዳንዱ ሰው 5 ብር ያግኙ!**\n\nከታች ያለውን **Share Now** ቁልፍ ተጭነው ለጓደኞችዎ ወይም ለግሩፖች በቀጥታ ይላኩ 👇\n\n{inv_link}", parse_mode="Markdown", reply_markup=sh_mk)

    elif c.data == "rules":
        bot.answer_callback_query(c.id)
        bot.send_message(c.message.chat.id, "📖 **የሳቅ በተራ ቢንጎ ህጎች፦**\n\n1️⃣ ክፍል (10, 20, 50, 100 ብር) እና ካርቴላ (እስከ 4) ይምረጡ።\n2️⃣ 24ቱም ቁጥሮች ሲሞሉ (Full House) BINGO ይጫኑ።\n3️⃣ 80% ደራሽ ወዲያውኑ ወደ ዋሌትዎ ይገባል!\n\n💬 አስተያየት ወይም እገዛ ከፈለጉ `/support መልዕክትዎን` ብለው ይላኩ።", parse_mode="Markdown")

@bot.message_handler(commands=["support"])
def support_msg(m):
    txt = m.text.replace("/support", "").strip()
    if not txt:
        bot.send_message(m.chat.id, "💬 አስተያየትዎን ወይም ጥያቄዎን ለመላክ እንዲህ ብለው ይጻፉ፦\n`/support ሰላም እገዛ እፈልጋለሁ`", parse_mode="Markdown")
    else:
        try: bot.send_message(ADMIN_ID, f"📩 **የደንበኛ አስተያየት ({m.from_user.first_name} - {m.chat.id}):**\n{txt}", parse_mode="Markdown")
        except: pass
        bot.send_message(m.chat.id, "✅ መልዕክትዎ ለአስተዳዳሪው (Admin) ተልኳል! በቅርቡ ምላሽ ያገኛሉ።")

    try:
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(url=f"{WEBAPP_URL}/{BOT_TOKEN}")
    except: pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
