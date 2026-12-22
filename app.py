import os
import sqlite3
import random
import time
from flask import Flask, request, jsonify, Response
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.environ.get("9170977297:AAFoxNttnjvyfcTg3-WWLIXaqDscUZ7gw5I")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7817612051"))
WEBAPP_URL = "https://onrender.com"

TELEBIRR_NO = "0930830854"
CBE_ACCOUNT = "1000712181722"
ACCOUNT_NAME = "ሳቅ በተራ ቢንጎ"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)

def init_db():
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        balance INTEGER DEFAULT 20
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        method TEXT,
        amount INTEGER,
        ref_code TEXT,
        status TEXT DEFAULT 'pending'
    )''')
    conn.commit()
    conn.close()

init_db()

HTML_PAGE = f"""<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>ሳቅ በተራ - ቢንጎ</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, sans-serif; }}
  body {{ background: #0f172a; color: #f8fafc; padding-bottom: 85px; user-select: none; }}
  .header {{ background: #1e293b; padding: 14px 16px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }}
  .brand {{ font-size: 18px; font-weight: 900; color: #f59e0b; }}
  .bal {{ background: rgba(16,185,129,0.15); border: 1px solid #10b981; color: #10b981; padding: 6px 14px; border-radius: 20px; font-weight: bold; }}
  .box {{ padding: 16px; max-width: 480px; margin: auto; }}
  .sec {{ display: none; }}
  .sec.active {{ display: block; }}
  .hero {{ background: linear-gradient(135deg, #f59e0b, #b45309); border-radius: 16px; padding: 18px; text-align: center; margin-bottom: 16px; }}
  .timer {{ background: rgba(0,0,0,0.3); display: inline-block; padding: 8px 20px; border-radius: 12px; font-size: 28px; font-weight: 900; margin: 8px 0; }}
  .card {{ background: #1e293b; border-radius: 14px; padding: 16px; margin-bottom: 16px; border: 1px solid #334155; }}
  .btn {{ width: 100%; padding: 14px; border: none; border-radius: 12px; font-size: 15px; font-weight: bold; cursor: pointer; background: #f59e0b; color: #000; }}
  .btn-g {{ background: #10b981; color: #fff; }}
  .btn-r {{ background: #ef4444; color: #fff; }}
  .btn-sm {{ width: auto; padding: 6px 12px; font-size: 13px; border-radius: 8px; }}
  .c-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; max-height: 240px; overflow-y: auto; margin-top: 12px; }}
  .c-num {{ background: #334155; padding: 12px 0; text-align: center; border-radius: 8px; font-weight: bold; cursor: pointer; }}
  .c-num.sel {{ background: #f59e0b; color: #000; }}
  .c-num.taken {{ background: #0f172a; color: #475569; text-decoration: line-through; }}
  .b-head, .b-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; text-align: center; }}
  .b-head {{ font-weight: 900; font-size: 22px; color: #f59e0b; margin-bottom: 8px; }}
  .cell {{ aspect-ratio: 1; background: #334155; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 19px; font-weight: bold; cursor: pointer; }}
  .cell.mark {{ background: #10b981; color: #fff; }}
  .cell.free {{ background: #f59e0b; color: #000; font-size: 13px; }}
  .ball {{ width: 68px; height: 68px; border-radius: 50%; background: #f59e0b; color: #000; font-size: 22px; font-weight: 900; display: flex; align-items: center; justify-content: center; margin: 8px auto; }}
  .inp {{ width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #334155; background: #0f172a; color: #fff; margin-bottom: 10px; font-size: 15px; }}
  .pay-box {{ background: #0f172a; padding: 12px; border-radius: 10px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #334155; }}
  .row {{ display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid #334155; font-size: 14px; }}
  .nav {{ position: fixed; bottom: 0; left: 0; right: 0; background: #1e293b; border-top: 1px solid #334155; display: flex; padding: 10px 0; }}
  .nav div {{ flex: 1; text-align: center; font-size: 12px; color: #94a3b8; cursor: pointer; }}
  .nav div.active {{ color: #f59e0b; font-weight: bold; }}
</style>
</head>
<body>
<div class="header">
  <div><div class="brand">🎉 ሳቅ በተራ ቢንጎ</div><div style="font-size:12px;color:#94a3b8" id="uName">ተጫዋች</div></div>
  <div class="bal" id="uBal">20 ETB</div>
</div>

<div class="box">
  <div id="home" class="sec active">
    <div class="hero">
      <div>ቀጣይ የ«ሳቅ በተራ» ጨዋታ ቀጠሮ</div>
      <div class="timer" id="tmr">02:00</div>
      <div>ሽልማት (Full House): <b>500 ETB</b></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;font-weight:bold;color:#f59e0b">
        <span>ካርቴላ ይምረጡ (10 ETB)</span>
        <span id="cLbl" style="color:#10b981">አልተመረጠም</span>
      </div>
      <div class="c-grid" id="cGrid"></div>
      <button class="btn" style="margin-top:14px" onclick="buyCartela()">ካርቴላውን ግዛና ጀምር</button>
    </div>
  </div>

  <div id="deposit" class="sec">
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:12px">💳 ሂሳብ መሙያ (Telebirr / CBE)</div>
      <div class="pay-box">
        <div><div style="font-size:12px;color:#94a3b8">Telebirr ({ACCOUNT_NAME})</div><b style="color:#38bdf8">{TELEBIRR_NO}</b></div>
        <button class="btn btn-sm" onclick="copyTxt('{TELEBIRR_NO}')">Copy</button>
      </div>
      <div class="pay-box">
        <div><div style="font-size:12px;color:#94a3b8">CBE ባንክ ({ACCOUNT_NAME})</div><b style="color:#a78bfa">{CBE_ACCOUNT}</b></div>
        <button class="btn btn-sm" onclick="copyTxt('{CBE_ACCOUNT}')">Copy</button>
      </div>
      <select id="payMethod" class="inp">
        <option value="Telebirr">በ Telebirr ከፍያለሁ</option>
        <option value="CBE">በ CBE ባንክ ከፍያለሁ</option>
      </select>
      <input type="number" id="payAmt" class="inp" placeholder="የከፈሉት ብር መጠን (ለምሳሌ 50)">
      <input type="text" id="payRef" class="inp" placeholder="የደረሰኝ ቁጥር (Transaction ID)">
      <button class="btn btn-g" onclick="submitDeposit()">ደረሰኝ ላክና ሂሳብ ሙላ</button>
    </div>
  </div>

  <div id="game" class="sec">
    <div class="card" style="text-align:center">
      <div style="font-size:12px;color:#94a3b8">የተጠራ ቁጥር (<span id="cnt">0</span>/75)</div>
      <div class="ball" id="ball">--</div>
    </div>
    <div class="card">
      <div style="margin-bottom:10px;font-weight:bold;color:#f59e0b">የእርስዎ ካርቴላ #<span id="actC">-</span> (Full House)</div>
      <div class="b-head"><span>B</span><span>I</span><span>N</span><span>G</span><span>O</span></div>
      <div class="b-grid" id="board"></div>
      <button class="btn btn-g" style="margin-top:14px" onclick="claimWin()">🎉 ሳቅ በተራ! (BINGO)</button>
    </div>
  </div>

  <div id="admin" class="sec">
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:10px">⚙️ የጨዋታ መቆጣጠሪያ</div>
      <div style="display:flex;gap:8px;margin-bottom:10px">
        <button class="btn btn-g" onclick="startDraw()">ጨዋታ አስጀምር</button>
        <button class="btn btn-r" onclick="resetGame()">አዲስ ዙር</button>
      </div>
      <div style="display:flex;gap:8px">
        <input type="number" id="mIn" placeholder="ደቂቃ" style="flex:1;padding:10px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff">
        <button class="btn" style="width:auto;padding:10px 16px" onclick="setTimer()">ሰዓት ሙላ</button>
      </div>
    </div>
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:8px">📥 የክፍያ ጥያቄዎች (Telebirr / CBE)</div>
      <div id="depList" style="color:#94a3b8;font-size:13px">በመጫን ላይ...</div>
    </div>
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:8px">👥 የተጫዋቾች ዝርዝር</div>
      <div id="usrList" style="color:#94a3b8;font-size:13px">በመጫን ላይ...</div>
    </div>
  </div>
</div>

<div class="nav">
  <div class="active" onclick="switchTab('home', this)">🏠 ዋና ገጽ</div>
  <div onclick="switchTab('deposit', this)">💰 ሂሳብ ሙላ</div>
  <div onclick="switchTab('game', this)">🎱 መጫወቻ</div>
  <div onclick="switchTab('admin', this); loadAdmin();">🛡️ Admin</div>
</div>

<script>
  const tg = window.Telegram ? window.Telegram.WebApp : null;
  if (tg) tg.expand();
  const tgUser = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : {{ id: 7817612051, first_name: "ተጫዋች" }};
  document.getElementById('uName').innerText = tgUser.first_name + " (ID: " + tgUser.id + ")";

  let bal = 20, sel = null, taken = [12, 45, 7], called = [], drawIv = null, sec = 120;

  function syncUser() {{
    fetch('/api/user', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, name: tgUser.first_name }})
    }}).then(r => r.json()).then(d => {{
      bal = d.balance;
      document.getElementById('uBal').innerText = bal + ' ETB';
    }});
  }}
  syncUser();

  function copyTxt(t) {{
    navigator.clipboard.writeText(t);
    alert("ኮፒ ተደርጓል: " + t);
  }}

  function switchTab(id, el) {{
    document.querySelectorAll('.sec').forEach(s => s.classList.remove('active'));
    document.getElementById(id).classList.add('active');
    document.querySelectorAll('.nav div').forEach(n => n.classList.remove('active'));
    if (el) el.classList.add('active');
  }}

  setInterval(function() {{
    if (sec > 0) {{
      sec--;
      let m = String(Math.floor(sec / 60)).padStart(2, '0');
      let s = String(sec % 60).padStart(2, '0');
      document.getElementById('tmr').innerText = m + ':' + s;
    }}
  }}, 1000);

  function setTimer() {{
    let m = parseInt(document.getElementById('mIn').value);
    if (m > 0) {{ sec = m * 60; alert('የጨዋታ ቀጠሮ በ ' + m + ' ደቂቃ ተስተካክሏል!'); }}
  }}

  const cGrid = document.getElementById('cGrid');
  for (let i = 1; i <= 100; i++) {{
    let d = document.createElement('div');
    d.className = 'c-num' + (taken.includes(i) ? ' taken' : '');
    d.innerText = i;
    d.onclick = function() {{
      if (taken.includes(i)) return;
      document.querySelectorAll('.c-num').forEach(e => e.classList.remove('sel'));
      d.classList.add('sel');
      sel = i;
      document.getElementById('cLbl').innerText = 'ካርቴላ #' + i;
    }};
    cGrid.appendChild(d);
  }}

  function submitDeposit() {{
    let method = document.getElementById('payMethod').value;
    let amount = parseInt(document.getElementById('payAmt').value);
    let ref = document.getElementById('payRef').value.trim();
    if (!amount || amount < 10 || !ref) return alert("እባክዎ ትክክለኛ የብር መጠን እና የደረሰኝ ቁጥር ያስገቡ!");
    fetch('/api/deposit', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, name: tgUser.first_name, method: method, amount: amount, ref: ref }})
    }}).then(r => r.json()).then(d => {{
      alert(d.msg);
      document.getElementById('payAmt').value = '';
      document.getElementById('payRef').value = '';
    }});
  }}

  function loadAdmin() {{
    fetch('/api/admin/data').then(r => r.json()).then(d => {{
      const dl = document.getElementById('depList');
      dl.innerHTML = d.deposits.length ? d.deposits.map(x => `
        <div class="row">
          <div><b>${{x.name}}</b> (${{x.method}})<br><span style="color:#10b981">${{x.amount}} ETB</span> • Ref: ${{x.ref}}</div>
          <div>
            <button class="btn btn-g btn-sm" onclick="approveDep(${{x.id}}, 'approve')">✅ አጽድቅ</button>
            <button class="btn btn-r btn-sm" onclick="approveDep(${{x.id}}, 'reject')">❌</button>
          </div>
        </div>
      `).join('') : 'አዲስ የክፍያ ጥያቄ የለም።';

      const ul = document.getElementById('usrList');
      ul.innerHTML = d.users.map(u => `
        <div class="row"><span>${{u.name}} (ID: ${{u.id}})</span><b style="color:#10b981">${{u.balance}} ETB</b></div>
      `).join('');
    }});
  }}

  function approveDep(id, action) {{
    fetch('/api/admin/deposit', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ id: id, action: action }})
    }}).then(r => r.json()).then(d => {{
      alert(d.msg);
      loadAdmin();
      syncUser();
    }});
  }}

  function makeBoard() {{
    const ranges = [[1, 15], [16, 30], [31, 45], [46, 60], [61, 75]];
    const cols = ranges.map(function(r) {{
      let nums = [];
      while (nums.length < 5) {{
        let x = Math.floor(Math.random() * (r[1] - r[0] + 1)) + r[0];
        if (!nums.includes(x)) nums.push(x);
      }}
      return nums;
    }});
    const bd = document.getElementById('board');
    bd.innerHTML = '';
    for (let row = 0; row < 5; row++) {{
      for (let col = 0; col < 5; col++) {{
        let c = document.createElement('div');
        c.className = 'cell';
        if (row === 2 && col === 2) {{
          c.innerText = 'FREE';
          c.classList.add('free', 'mark');
        }} else {{
          let num = cols[col][row];
          c.innerText = num;
          c.onclick = function() {{
            if (called.includes(num)) c.classList.toggle('mark');
            else alert('ቁጥር ' + num + ' ገና አልተጠራም!');
          }};
        }}
        bd.appendChild(c);
      }}
    }}
  }}

  function buyCartela() {{
    if (!sel) return alert('እባክዎ መጀመሪያ ካርቴላ ይምረጡ!');
    if (bal < 10) return alert('በቂ ቀሪ ሂሳብ የለዎትም! እባክዎ መጀመሪያ «💰 ሂሳብ ሙላ» የሚለውን ይጫኑ።');
    fetch('/api/spend', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, amount: 10 }})
    }}).then(r => r.json()).then(d => {{
      if (!d.ok) return alert(d.msg);
      bal = d.balance;
      document.getElementById('uBal').innerText = bal + ' ETB';
      document.getElementById('actC').innerText = sel;
      makeBoard();
      switchTab('game', document.querySelectorAll('.nav div')[2]);
      startDraw();
    }});
  }}

  function startDraw() {{
    if (drawIv) return;
    drawIv = setInterval(function() {{
      if (called.length >= 75) return clearInterval(drawIv);
      let n;
      do {{ n = Math.floor(Math.random() * 75) + 1; }} while (called.includes(n));
      called.push(n);
      let L = n <= 15 ? 'B' : n <= 30 ? 'I' : n <= 45 ? 'N' : n <= 60 ? 'G' : 'O';
      document.getElementById('ball').innerText = L + '-' + n;
      document.getElementById('cnt').innerText = called.length;
    }}, 3000);
  }}

  function claimWin() {{
    let cs = document.querySelectorAll('.cell:not(.free)');
    if (cs.length === 24 && Array.from(cs).every(c => c.classList.contains('mark'))) {{
      clearInterval(drawIv);
      fetch('/api/win', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ user_id: tgUser.id, prize: 500 }})
      }}).then(r => r.json()).then(d => {{
        bal = d.balance;
        document.getElementById('uBal').innerText = bal + ' ETB';
        alert('🎉 እንኳን ደስ አለዎት! Full House አሸንፈዋል! 500 ETB ወደ ሂሳብዎ ገብቷል።');
      }});
    }} else {{
      alert('❌ Full House አልሞላም! ሁሉም 24 ቁጥሮች መጠራት አለባቸው።');
    }}
  }}

  function resetGame() {{
    clearInterval(drawIv);
    drawIv = null;
    called = [];
    document.getElementById('ball').innerText = '--';
    document.getElementById('cnt').innerText = '0';
    alert('አዲስ ዙር ተጀምሯል!');
  }}
</script>
</body>
</html>"""

@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")

@app.route("/api/user", methods=["POST"])
def api_user():
    data = request.json
    uid = int(data.get("user_id", 0))
    name = data.get("name", "ተጫዋች")
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, name, balance) VALUES (?, ?, 20)", (uid, name))
        conn.commit()
        bal = 20
    else:
        bal = row[0]
    conn.close()
    return jsonify({"balance": bal})

@app.route("/api/deposit", methods=["POST"])
def api_deposit():
    data = request.json
    uid = int(data.get("user_id", 0))
    name = data.get("name", "ተጫዋች")
    method = data.get("method")
    amount = int(data.get("amount", 0))
    ref = data.get("ref", "")

    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("INSERT INTO deposits (user_id, name, method, amount, ref_code) VALUES (?, ?, ?, ?, ?)",
              (uid, name, method, amount, ref))
    conn.commit()
    conn.close()

    try:
        bot.send_message(ADMIN_ID, f"💰 አዲስ የክፍያ ጥያቄ!\n👤 ተጫዋች: {name}\n🏦 መንገድ: {method}\n💵 መጠን: {amount} ETB\n🧾 Ref: {ref}\n\nበAdmin Dashboard ላይ ያጽድቁት።")
    except Exception:
        pass
    return jsonify({"msg": "✅ የክፍያ ደረሰኝዎ ተልኳል! Admin እንዳጸደቀው ሂሳብዎ ይጨምራል።"})

@app.route("/api/admin/data", methods=["GET"])
def api_admin_data():
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT id, name, method, amount, ref_code FROM deposits WHERE status = 'pending'")
    deps = [{"id": r[0], "name": r[1], "method": r[2], "amount": r[3], "ref": r[4]} for r in c.fetchall()]
    c.execute("SELECT user_id, name, balance FROM users")
    usrs = [{"id": r[0], "name": r[1], "balance": r[2]} for r in c.fetchall()]
    conn.close()
    return jsonify({"deposits": deps, "users": usrs})

@app.route("/api/admin/deposit", methods=["POST"])
def api_admin_deposit():
    data = request.json
    dep_id = int(data.get("id"))
    action = data.get("action")

    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT user_id, amount FROM deposits WHERE id = ? AND status = 'pending'", (dep_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"msg": "ጥያቄው አልተገኘም ወይም ቀድሞ ተስተናግዷል።"})

    uid, amount = row
    if action == "approve":
        c.execute("UPDATE deposits SET status = 'approved' WHERE id = ?", (dep_id,))
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, uid))
        msg = f"✅ {amount} ETB ጸድቆ ወደ ተጫዋቹ ሂሳብ ገብቷል!"
    else:
        c.execute("UPDATE deposits SET status = 'rejected' WHERE id = ?", (dep_id,))
        msg = "❌ የክፍያ ጥያቄው ውድቅ ተደርጓል።"

    conn.commit()
    conn.close()
    return jsonify({"msg": msg})

@app.route("/api/spend", methods=["POST"])
def api_spend():
    data = request.json
    uid = int(data.get("user_id", 0))
    amt = int(data.get("amount", 10))
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    row = c.fetchone()
    if not row or row[0] < amt:
        conn.close()
        return jsonify({"ok": False, "msg": "በቂ ቀሪ ሂሳብ የለዎትም!"})
    new_bal = row[0] - amt
    c.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_bal, uid))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "balance": new_bal})

@app.route("/api/win", methods=["POST"])
def api_win():
    data = request.json
    uid = int(data.get("user_id", 0))
    prize = int(data.get("prize", 500))
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (prize, uid))
    conn.commit()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    new_bal = c.fetchone()[0]
    conn.close()
    return jsonify({"balance": new_bal})

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    json_str = request.get_data().decode("UTF-8")
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return "OK", 200

@bot.message_handler(commands=["start"])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text="🎉 ሳቅ በተራ ቢንጎ ክፈት", web_app=WebAppInfo(url=WEBAPP_URL)))
    bot.send_message(message.chat.id, "ወደ **ሳቅ በተራ ቢንጎ** እንኳን በደህና መጡ! 👇", parse_mode="Markdown", reply_markup=markup)

with app.app_context():
    try:
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(url=f"{WEBAPP_URL}/{BOT_TOKEN}")
    except Exception as e:
        print("Webhook error:", e)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

