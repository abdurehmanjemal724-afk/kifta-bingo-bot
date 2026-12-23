import os
import sqlite3
import random
import threading
import time
from flask import Flask, request, jsonify, Response
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7817612051"))
WEBAPP_URL = "https://kifta-bingo-bot.onrender.com"

TELEBIRR_NO = "0930830854"
CBE_ACCOUNT = "1000712181722"
ACCOUNT_NAME = "ሳቅ በተራ ቢንጎ"
TICKET_PRICE = 10

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)

# 1. Database Setup
def init_db():
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, balance INTEGER DEFAULT 20)")
    c.execute("CREATE TABLE IF NOT EXISTS deposits (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, method TEXT, amount INTEGER, ref_code TEXT, status TEXT DEFAULT 'pending')")
    c.execute("CREATE TABLE IF NOT EXISTS withdraws (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, method TEXT, account TEXT, amount INTEGER, status TEXT DEFAULT 'pending')")
    conn.commit()
    conn.close()

init_db()

# 2. Live Multiplayer State (80/20 Dynamic Jackpot)
game_state = {
    "status": "waiting",  # waiting | playing | ended
    "countdown": 120,
    "called": [],
    "taken": [],
    "winner": None,
    "prize": 0,
    "house_cut": 0
}

def update_prize():
    total_pool = len(game_state["taken"]) * TICKET_PRICE
    game_state["prize"] = int(total_pool * 0.80)      # 80% ለአሸናፊው (ደራሽ)
    game_state["house_cut"] = total_pool - game_state["prize"]  # 20% ለቤቱ

def multiplayer_loop():
    tick = 0
    while True:
        time.sleep(1)
        if game_state["status"] == "waiting":
            if game_state["countdown"] > 0:
                game_state["countdown"] -= 1
            elif len(game_state["taken"]) > 0:
                game_state["status"] = "playing"
        elif game_state["status"] == "playing":
            tick += 1
            if tick >= 4:
                tick = 0
                if len(game_state["called"]) < 75:
                    rem = [n for n in range(1, 76) if n not in game_state["called"]]
                    if rem:
                        game_state["called"].append(random.choice(rem))
                else:
                    game_state["status"] = "ended"

threading.Thread(target=multiplayer_loop, daemon=True).start()

# 3. Frontend HTML (1-75 Master Board, Auto-Mark, Voice, 80/20 Jackpot)
HTML_PAGE = f"""<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>ሳቅ በተራ - ቢንጎ</title>
<script src="https://telegram.org/js/telegram-web-app.js></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, sans-serif; }}
  body {{ background: #0f172a; color: #f8fafc; padding-bottom: 85px; user-select: none; }}
  .header {{ background: #1e293b; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }}
  .brand {{ font-size: 18px; font-weight: 900; color: #f59e0b; }}
  .bal {{ background: rgba(16,185,129,0.15); border: 1px solid #10b981; color: #10b981; padding: 6px 14px; border-radius: 20px; font-weight: bold; }}
  .stats-bar {{ background: #020617; padding: 10px 12px; display: grid; grid-template-columns: repeat(3, 1fr); text-/js/telegram-web-app.jsalign: center; border-bottom: 1px solid #1e293b; font-size: 12px; }}
  .stats-bar {{ background: #020617; padding: 10px 12px; display: grid; grid-template-columns: repeat(3, 1fr); text-align: center; border-bottom: 1px solid #1e293b; font-size: 12px; }}
  .box {{ padding: 14px; max-width: 480px; margin: auto; }}
  .sec {{ display: none; }}
  .sec.active {{ display: block; }}
  .hero {{ background: linear-gradient(135deg, #f59e0b, #b45309); border-radius: 16px; padding: 16px; text-align: center; margin-bottom: 14px; }}
  .timer {{ background: rgba(0,0,0,0.3); display: inline-block; padding: 6px 18px; border-radius: 12px; font-size: 26px; font-weight: 900; margin: 6px 0; }}
  .winner-box {{ background: linear-gradient(135deg, #10b981, #047857); padding: 12px; border-radius: 12px; text-align: center; margin-bottom: 12px; font-weight: bold; display: none; }}
  .card {{ background: #1e293b; border-radius: 14px; padding: 14px; margin-bottom: 14px; border: 1px solid #334155; }}
  .btn {{ width: 100%; padding: 13px; border: none; border-radius: 12px; font-size: 15px; font-weight: bold; cursor: pointer; background: #f59e0b; color: #000; }}
  .btn-g {{ background: #10b981; color: #fff; }}
  .btn-r {{ background: #ef4444; color: #fff; }}
  .btn-sm {{ width: auto; padding: 6px 12px; font-size: 13px; border-radius: 8px; }}
  .c-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; max-height: 230px; overflow-y: auto; margin-top: 10px; }}
  .c-num {{ background: #334155; padding: 11px 0; text-align: center; border-radius: 8px; font-weight: bold; cursor: pointer; }}
  .c-num.sel {{ background: #f59e0b; color: #000; }}
  .c-num.taken {{ background: #0f172a; color: #475569; text-decoration: line-through; cursor: not-allowed; }}

  /* 1-75 Master Board */
  .master-wrap {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; margin-top: 8px; }}
  .m-col {{ background: #0f172a; border-radius: 8px; padding: 4px; }}
  .m-head {{ text-align: center; font-weight: 900; color: #38bdf8; font-size: 14px; padding-bottom: 4px; border-bottom: 1px solid #1e293b; margin-bottom: 4px; }}
  .m-nums {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 2px; }}
  .m-cell {{ font-size: 10px; text-align: center; padding: 3px 0; border-radius: 4px; color: #64748b; background: #1e293b; }}
  .m-cell.lit {{ background: #f59e0b; color: #000; font-weight: 900; }}

  /* Player 5x5 Card */
  .b-head, .b-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; text-align: center; }}
  .b-head {{ font-weight: 900; font-size: 20px; color: #f59e0b; margin-bottom: 6px; }}
  .cell {{ aspect-ratio: 1; background: #334155; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: bold; cursor: pointer; }}
  .cell.mark {{ background: #10b981; color: #fff; }}
  .cell.free {{ background: #f59e0b; color: #000; font-size: 12px; }}
  .ball {{ width: 58px; height: 58px; border-radius: 50%; background: #10b981; color: #fff; font-size: 20px; font-weight: 900; display: flex; align-items: center; justify-content: center; margin: 6px auto; }}
  .toggles {{ display: flex; justify-content: space-between; margin-top: 10px; font-size: 13px; }}
  .tog-btn {{ background: #334155; color: #fff; border: none; padding: 6px 12px; border-radius: 20px; font-weight: bold; cursor: pointer; }}
  .tog-btn.on {{ background: #10b981; }}

  .inp {{ width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #334155; background: #0f172a; color: #fff; margin-bottom: 10px; font-size: 15px; }}
  .pay-box {{ background: #0f172a; padding: 12px; border-radius: 10px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #334155; }}
  .row {{ display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid #334155; font-size: 14px; }}
  .nav {{ position: fixed; bottom: 0; left: 0; right: 0; background: #1e293b; border-top: 1px solid #334155; display: flex; padding: 10px 0; z-index: 99; }}
  .nav div {{ flex: 1; text-align: center; font-size: 12px; color: #94a3b8; cursor: pointer; }}
  .nav div.active {{ color: #f59e0b; font-weight: bold; }}
</style>
</head>
<body>
<div class="header">
  <div><div class="brand">🎉 ሳቅ በተራ ቢንጎ</div><div style="font-size:11px;color:#94a3b8" id="uName">ተጫዋች</div></div>
  <div class="bal" id="uBal">0 ETB</div>
</div>

<!-- LIVE 80/20 STATS BAR -->
<div class="stats-bar">
  <div>ተጫዋቾች / ካርቴላ<b style="color:#38bdf8"><span id="stTaken">0</span> / 100</b></div>
  <div>ደራሽ (80% ሽልማት)<b style="color:#f59e0b"><span id="stPrize">0</span> ብር</b></div>
  <div>የተጠሩ ቁጥሮች<b style="color:#10b981"><span id="stCalled">0</span> / 75</b></div>
</div>

<div class="box">
  <div id="winnerBanner" class="winner-box"></div>

  <!-- 1. HOME & CARTELA -->
  <div id="home" class="sec active">
    <div class="hero">
      <div id="gameStatusTxt" style="font-size:14px">ቀጣይ የ«ሳቅ በተራ» ጨዋታ ቀጠሮ</div>
      <div class="timer" id="tmr">02:00</div>
      <div style="font-size:12px">የካርቴላ ዋጋ: <b>10 ብር</b> (80% ለአሸናፊ)</div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;font-weight:bold;color:#f59e0b">
        <span>ካርቴላ ይምረጡ (1–100)</span>
        <span id="cLbl" style="color:#10b981">አልተመረጠም</span>
      </div>
      <div class="c-grid" id="cGrid"></div>
      <button class="btn" style="margin-top:12px" onclick="buyCartela()">ካርቴላውን ግዛና ጨዋታውን ተቀላቀል</button>
    </div>
  </div>

  <!-- 2. WALLET (DEPOSIT & WITHDRAW) -->
  <div id="wallet" class="sec">
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:10px">💳 ሂሳብ መሙያ (Telebirr / CBE)</div>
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
      <button class="btn btn-g" onclick="submitDeposit()">ደረሰኝ ላክ</button>
    </div>

    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:10px">💸 ገንዘብ ማውጫ (Withdraw)</div>
      <select id="wdMethod" class="inp">
        <option value="Telebirr">በ Telebirr ይላክልኝ</option>
        <option value="CBE">በ CBE ባንክ ይላክልኝ</option>
      </select>
      <input type="text" id="wdAcc" class="inp" placeholder="የእርስዎ ስልክ ቁጥር ወይም CBE አካውንት">
      <input type="number" id="wdAmt" class="inp" placeholder="ማውጣት የሚፈልጉት ብር (ቢያንስ 50 ብር)">
      <button class="btn" onclick="submitWithdraw()">ገንዘብ ወጪ አድርግ</button>
    </div>
  </div>

  <!-- 3. LIVE GAME (1-75 MASTER BOARD + AUTO-MARK + VOICE) -->
  <div id="game" class="sec">
    <div class="card" style="padding:12px">
      <div style="text-align:center;font-size:12px;color:#94a3b8" id="callStatus">ቁጥሮች እየተጠሩ ነው...</div>
      <div class="ball" id="ball">--</div>
      <div class="master-wrap" id="masterBoard"></div>
      <div class="toggles">
        <button id="autoBtn" class="tog-btn on" onclick="toggleAuto()">🤖 አውቶማቲክ: ON</button>
        <button id="voiceBtn" class="tog-btn on" onclick="toggleVoice()">🔊 ድምፅ: ON</button>
      </div>
    </div>

    <div class="card">
      <div style="margin-bottom:8px;font-weight:bold;color:#f59e0b">የእርስዎ ካርቴላ #<span id="actC">-</span> (Full House)</div>
      <div class="b-head"><span>B</span><span>I</span><span>N</span><span>G</span><span>O</span></div>
      <div class="b-grid" id="board"></div>
      <button class="btn btn-g" style="margin-top:12px" onclick="claimWin()">🎉 ሳቅ በተራ! (BINGO - Full House)</button>
    </div>
  </div>

  <!-- 4. ADMIN DASHBOARD -->
  <div id="admin" class="sec">
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:10px">⚙️ የጨዋታ መቆጣጠሪያ</div>
      <div style="display:flex;gap:8px;margin-bottom:10px">
        <button class="btn btn-g" onclick="adminGame('start')">ጨዋታ አስጀምር</button>
        <button class="btn btn-r" onclick="adminGame('reset')">አዲስ ዙር</button>
      </div>
      <div style="display:flex;gap:8px">
        <input type="number" id="mIn" placeholder="ደቂቃ" style="flex:1;padding:10px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff">
        <button class="btn" style="width:auto;padding:10px 16px" onclick="adminGame('timer')">ሰዓት ሙላ</button>
      </div>
    </div>
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:8px">📥 የክፍያ ጥያቄዎች (Deposit)</div>
      <div id="depList" style="color:#94a3b8;font-size:13px">በመጫን ላይ...</div>
    </div>
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:8px">📤 የገንዘብ ማውጫ ጥያቄዎች (Withdraw)</div>
      <div id="wdList" style="color:#94a3b8;font-size:13px">በመጫን ላይ...</div>
    </div>
    <div class="card">
      <div style="font-weight:bold;color:#f59e0b;margin-bottom:8px">👥 የተጫዋቾች ዝርዝር</div>
      <div id="usrList" style="color:#94a3b8;font-size:13px">በመጫን ላይ...</div>
    </div>
  </div>
</div>

<div class="nav">
  <div class="active" onclick="switchTab('home', this)">🏠 ዋና ገጽ</div>
  <div onclick="switchTab('wallet', this)">💰 ሂሳብ/ወጪ</div>
  <div onclick="switchTab('game', this)">🎱 መጫወቻ</div>
  <div id="adminNavBtn" style="display:none" onclick="switchTab('admin', this); loadAdmin();">🛡️ Admin</div>
</div>

<script>
  const tg = window.Telegram ? window.Telegram.WebApp : null;
  if (tg) tg.expand();
  const tgUser = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : {{ id: 0, first_name: "ተጫዋች" }};
  document.getElementById('uName').innerText = tgUser.first_name + " (ID: " + tgUser.id + ")";

  let bal = 0, sel = null, calledNumbers = [], lastSpoken = null, autoMark = true, voiceOn = true;

  function toggleAuto() {{
    autoMark = !autoMark;
    const b = document.getElementById('autoBtn');
    b.innerText = autoMark ? '🤖 አውቶማቲክ: ON' : '🤖 አውቶማቲክ: OFF';
    b.classList.toggle('on', autoMark);
  }}

  function toggleVoice() {{
    voiceOn = !voiceOn;
    const b = document.getElementById('voiceBtn');
    b.innerText = voiceOn ? '🔊 ድምፅ: ON' : '🔇 ድምፅ: OFF';
    b.classList.toggle('on', voiceOn);
  }}

  function speakNumber(letter, num) {{
    if (!voiceOn || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const msg = new SpeechSynthesisUtterance(letter + " " + num);
    msg.rate = 0.95;
    window.speechSynthesis.speak(msg);
  }}

  function syncUser() {{
    fetch('/api/user', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, name: tgUser.first_name }})
    }}).then(r => r.json()).then(d => {{
      bal = d.balance;
      document.getElementById('uBal').innerText = bal + ' ብር';
      if (d.is_admin) document.getElementById('adminNavBtn').style.display = 'block';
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

  // Build 1-75 Master Board
  const mb = document.getElementById('masterBoard');
  const letters = ['B', 'I', 'N', 'G', 'O'];
  for (let c = 0; c < 5; c++) {{
    let col = document.createElement('div');
    col.className = 'm-col';
    col.innerHTML = `<div class="m-head">${{letters[c]}}</div><div class="m-nums" id="mcol-${{c}}"></div>`;
    mb.appendChild(col);
    let grid = col.querySelector('.m-nums');
    for (let n = c * 15 + 1; n <= (c + 1) * 15; n++) {{
      let cell = document.createElement('div');
      cell.className = 'm-cell';
      cell.id = 'mnum-' + n;
      cell.innerText = n;
      grid.appendChild(cell);
    }}
  }}

  // Build 1-100 Cartela Grid
  const cGrid = document.getElementById('cGrid');
  for (let i = 1; i <= 100; i++) {{
    let d = document.createElement('div');
    d.className = 'c-num';
    d.id = 'cartela-' + i;
    d.innerText = i;
    d.onclick = function() {{
      if (d.classList.contains('taken')) return;
      document.querySelectorAll('.c-num').forEach(e => e.classList.remove('sel'));
      d.classList.add('sel');
      sel = i;
      document.getElementById('cLbl').innerText = 'ካርቴላ #' + i;
    }};
    cGrid.appendChild(d);
  }}

  // Live Sync (Every 1 Second)
  setInterval(function() {{
    fetch('/api/state').then(r => r.json()).then(st => {{
      let m = String(Math.floor(st.countdown / 60)).padStart(2, '0');
      let s = String(st.countdown % 60).padStart(2, '0');
      document.getElementById('tmr').innerText = m + ':' + s;
      document.getElementById('stTaken').innerText = st.taken.length;
      document.getElementById('stPrize').innerText = st.prize;
      document.getElementById('stCalled').innerText = st.called.length;

      document.getElementById('gameStatusTxt').innerText = st.status === 'playing' ? '🔴 ጨዋታው ተጀምሯል! ቁጥሮች እየተጠሩ ነው...' : 'ቀጣይ የ«ሳቅ በተራ» ጨዋታ ቀጠሮ';

      const wb = document.getElementById('winnerBanner');
      if (st.winner) {{
        wb.style.display = 'block';
        wb.innerText = '🏆 አሸናፊ: ' + st.winner + ' (' + st.prize + ' ብር)!';
      }} else {{
        wb.style.display = 'none';
      }}

      for (let i = 1; i <= 100; i++) {{
        let el = document.getElementById('cartela-' + i);
        if (st.taken.includes(i)) el.classList.add('taken');
        else el.classList.remove('taken');
      }}

      // Light up 1-75 Master Board
      for (let n = 1; n <= 75; n++) {{
        let mc = document.getElementById('mnum-' + n);
        if (st.called.includes(n)) mc.classList.add('lit');
        else mc.classList.remove('lit');
      }}

      calledNumbers = st.called;
      if (calledNumbers.length > 0) {{
        let last = calledNumbers[calledNumbers.length - 1];
        let L = last <= 15 ? 'B' : last <= 30 ? 'I' : last <= 45 ? 'N' : last <= 60 ? 'G' : 'O';
        document.getElementById('ball').innerText = L + '-' + last;

        if (last !== lastSpoken) {{
          lastSpoken = last;
          speakNumber(L, last);
        }}

        if (autoMark) {{
          document.querySelectorAll('.cell[data-num]').forEach(c => {{
            if (calledNumbers.includes(parseInt(c.dataset.num))) c.classList.add('mark');
          }});
        }}
      }} else {{
        document.getElementById('ball').innerText = '--';
        lastSpoken = null;
      }}
    }});
  }}, 1000);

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

  function submitWithdraw() {{
    let method = document.getElementById('wdMethod').value;
    let account = document.getElementById('wdAcc').value.trim();
    let amount = parseInt(document.getElementById('wdAmt').value);
    if (!account || !amount || amount < 50) return alert("እባክዎ ትክክለኛ አካውንት እና ቢያንስ 50 ብር ያስገቡ!");
    fetch('/api/withdraw', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, name: tgUser.first_name, method: method, account: account, amount: amount }})
    }}).then(r => r.json()).then(d => {{
      alert(d.msg);
      if (d.ok) {{
        bal = d.balance;
        document.getElementById('uBal').innerText = bal + ' ብር';
        document.getElementById('wdAmt').value = '';
      }}
    }});
  }}

  function loadAdmin() {{
    fetch('/api/admin/data?uid=' + tgUser.id).then(r => r.json()).then(d => {{
      if (!d.ok) return;
      document.getElementById('depList').innerHTML = d.deposits.length ? d.deposits.map(x => `
        <div class="row">
          <div><b>${{x.name}}</b> (${{x.method}})<br><span style="color:#10b981">${{x.amount}} ብር</span> • Ref: ${{x.ref}}</div>
          <div>
            <button class="btn btn-g btn-sm" onclick="adminDep(${{x.id}}, 'approve')">✅ አጽድቅ</button>
            <button class="btn btn-r btn-sm" onclick="adminDep(${{x.id}}, 'reject')">❌</button>
          </div>
        </div>
      `).join('') : 'አዲስ የክፍያ ጥያቄ የለም።';

      document.getElementById('wdList').innerHTML = d.withdraws.length ? d.withdraws.map(w => `
        <div class="row">
          <div><b>${{w.name}}</b> (${{w.method}})<br>Acc: <b>${{w.account}}</b> • <span style="color:#f59e0b">${{w.amount}} ብር</span></div>
          <button class="btn btn-g btn-sm" onclick="adminWd(${{w.id}})">✅ ተከፍሏል</button>
        </div>
      `).join('') : 'አዲስ የወጪ ጥያቄ የለም።';

      document.getElementById('usrList').innerHTML = d.users.map(u => `
        <div class="row"><span>${{u.name}} (ID: ${{u.id}})</span><b style="color:#10b981">${{u.balance}} ብር</b></div>
      `).join('');
    }});
  }}

  function adminDep(id, action) {{
    fetch('/api/admin/deposit', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ uid: tgUser.id, id: id, action: action }})
    }}).then(r => r.json()).then(d => {{ alert(d.msg); loadAdmin(); syncUser(); }});
  }}

  function adminWd(id) {{
    fetch('/api/admin/withdraw', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ uid: tgUser.id, id: id }})
    }}).then(r => r.json()).then(d => {{ alert(d.msg); loadAdmin(); }});
  }}

  function adminGame(action) {{
    let mins = parseInt(document.getElementById('mIn').value) || 2;
    fetch('/api/admin/game', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ uid: tgUser.id, action: action, minutes: mins }})
    }}).then(r => r.json()).then(d => alert(d.msg));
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
          c.dataset.num = num;
          c.onclick = function() {{
            if (calledNumbers.includes(num)) c.classList.toggle('mark');
            else alert('ቁጥር ' + num + ' ገና አልተጠራም!');
          }};
        }}
        bd.appendChild(c);
      }}
    }}
  }}

  function buyCartela() {{
    if (!sel) return alert('እባክዎ መጀመሪያ ካርቴላ ይምረጡ!');
    fetch('/api/buy', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ user_id: tgUser.id, cartela: sel }})
    }}).then(r => r.json()).then(d => {{
      if (!d.ok) return alert(d.msg);
      bal = d.balance;
      document.getElementById('uBal').innerText = bal + ' ብር';
      document.getElementById('actC').innerText = sel;
      makeBoard();
      switchTab('game', document.querySelectorAll('.nav div')[2]);
    }});
  }}

  function claimWin() {{
    let cs = document.querySelectorAll('.cell:not(.free)');
    if (cs.length === 24 && Array.from(cs).every(c => c.classList.contains('mark'))) {{
      fetch('/api/win', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ user_id: tgUser.id, name: tgUser.first_name }})
      }}).then(r => r.json()).then(d => {{
        if (!d.ok) return alert(d.msg);
        bal = d.balance;
        document.getElementById('uBal').innerText = bal + ' ብር';
        alert('🎉 እንኳን ደስ አለዎት! Full House አሸንፈዋል! ' + d.prize + ' ብር ወደ ሂሳብዎ ገብቷል።');
      }});
    }} else {{
      alert('❌ Full House አልሞላም! ሁሉም 24 ቁጥሮች መጠራት አለባቸው።');
    }}
  }}
</script>
</body>
</html>"""

# 4. Backend APIs
@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")

@app.route("/api/state", methods=["GET"])
def api_state():
    return jsonify(game_state)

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
    return jsonify({"balance": bal, "is_admin": uid == ADMIN_ID})

@app.route("/api/buy", methods=["POST"])
def api_buy():
    data = request.json
    uid = int(data.get("user_id", 0))
    cartela = int(data.get("cartela", 0))
    if cartela in game_state["taken"]:
        return jsonify({"ok": False, "msg": "ይህ ካርቴላ በሌላ ተጫዋች ተይዟል!"})
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    row = c.fetchone()
    if not row or row[0] < TICKET_PRICE:
        conn.close()
        return jsonify({"ok": False, "msg": "በቂ ቀሪ ሂሳብ የለዎትም! እባክዎ ሂሳብ ይሙሉ።"})
    new_bal = row[0] - TICKET_PRICE
    c.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_bal, uid))
    conn.commit()
    conn.close()
    game_state["taken"].append(cartela)
    update_prize()
    return jsonify({"ok": True, "balance": new_bal})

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
    c.execute("INSERT INTO deposits (user_id, name, method, amount, ref_code) VALUES (?, ?, ?, ?, ?)", (uid, name, method, amount, ref))
    conn.commit()
    conn.close()
    try:
        bot.send_message(ADMIN_ID, f"💰 አዲስ የክፍያ ጥያቄ!\n👤 ተጫዋች: {name}\n🏦 መንገድ: {method}\n💵 መጠን: {amount} ብር\n🧾 Ref: {ref}")
    except Exception:
        pass
    return jsonify({"msg": "✅ የክፍያ ደረሰኝዎ ተልኳል! Admin እንዳጸደቀው ሂሳብዎ ይጨምራል።"})

@app.route("/api/withdraw", methods=["POST"])
def api_withdraw():
    data = request.json
    uid = int(data.get("user_id", 0))
    name = data.get("name", "ተጫዋች")
    method = data.get("method")
    account = data.get("account", "")
    amount = int(data.get("amount", 0))
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    row = c.fetchone()
    if not row or row[0] < amount or amount < 50:
        conn.close()
        return jsonify({"ok": False, "msg": "በቂ ቀሪ ሂሳብ የለዎትም (ዝቅተኛው 50 ብር ነው)!"})
    new_bal = row[0] - amount
    c.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_bal, uid))
    c.execute("INSERT INTO withdraws (user_id, name, method, account, amount) VALUES (?, ?, ?, ?, ?)", (uid, name, method, account, amount))
    conn.commit()
    conn.close()
    try:
        bot.send_message(ADMIN_ID, f"💸 የገንዘብ ማውጫ ጥያቄ!\n👤 ተጫዋች: {name}\n🏦 መንገድ: {method}\n🔢 አካውንት: {account}\n💵 መጠን: {amount} ብር")
    except Exception:
        pass
    return jsonify({"ok": True, "balance": new_bal, "msg": "✅ የወጪ ጥያቄዎ ተልኳል! በቅርቡ ወደ አካውንትዎ ይላካል።"})

@app.route("/api/win", methods=["POST"])
def api_win():
    data = request.json
    uid = int(data.get("user_id", 0))
    name = data.get("name", "ተጫዋች")
    if game_state["winner"]:
        return jsonify({"ok": False, "msg": f"ይህ ዙር ቀድሞ በ {game_state['winner']} ተሸንፏል!"})
    prize = game_state["prize"]
    game_state["winner"] = name
    game_state["status"] = "ended"
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (prize, uid))
    conn.commit()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
    new_bal = c.fetchone()[0]
    conn.close()
    return jsonify({"ok": True, "balance": new_bal, "prize": prize})

@app.route("/api/admin/data", methods=["GET"])
def api_admin_data():
    if int(request.args.get("uid", 0)) != ADMIN_ID:
        return jsonify({"ok": False})
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT id, name, method, amount, ref_code FROM deposits WHERE status = 'pending'")
    deps = [{"id": r[0], "name": r[1], "method": r[2], "amount": r[3], "ref": r[4]} for r in c.fetchall()]
    c.execute("SELECT id, name, method, account, amount FROM withdraws WHERE status = 'pending'")
    wds = [{"id": r[0], "name": r[1], "method": r[2], "account": r[3], "amount": r[4]} for r in c.fetchall()]
    c.execute("SELECT user_id, name, balance FROM users")
    usrs = [{"id": r[0], "name": r[1], "balance": r[2]} for r in c.fetchall()]
    conn.close()
    return jsonify({"ok": True, "deposits": deps, "withdraws": wds, "users": usrs})

@app.route("/api/admin/deposit", methods=["POST"])
def api_admin_deposit():
    data = request.json
    if int(data.get("uid", 0)) != ADMIN_ID:
        return jsonify({"msg": "ፈቃድ የለዎትም!"})
    dep_id = int(data.get("id"))
    action = data.get("action")
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("SELECT user_id, amount FROM deposits WHERE id = ? AND status = 'pending'", (dep_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"msg": "ቀድሞ ተስተናግዷል።"})
    uid, amount = row
    if action == "approve":
        c.execute("UPDATE deposits SET status = 'approved' WHERE id = ?", (dep_id,))
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, uid))
        msg = f"✅ {amount} ብር ጸድቆ ተጨምሯል!"
    else:
        c.execute("UPDATE deposits SET status = 'rejected' WHERE id = ?", (dep_id,))
        msg = "❌ ውድቅ ተደርጓል።"
    conn.commit()
    conn.close()
    return jsonify({"msg": msg})

@app.route("/api/admin/withdraw", methods=["POST"])
def api_admin_withdraw():
    data = request.json
    if int(data.get("uid", 0)) != ADMIN_ID:
        return jsonify({"msg": "ፈቃድ የለዎትም!"})
    wd_id = int(data.get("id"))
    conn = sqlite3.connect("sak_betera.db")
    c = conn.cursor()
    c.execute("UPDATE withdraws SET status = 'paid' WHERE id = ?", (wd_id,))
    conn.commit()
    conn.close()
    return jsonify({"msg": "✅ ክፍያው እንደተፈጸመ ተመዝግቧል!"})

@app.route("/api/admin/game", methods=["POST"])
def api_admin_game():
    data = request.json
    if int(data.get("uid", 0)) != ADMIN_ID:
        return jsonify({"msg": "ፈቃድ የለዎትም!"})
    act = data.get("action")
    if act == "start":
        game_state["status"] = "playing"
        return jsonify({"msg": "🔴 ጨዋታው ተጀምሯል!"})
    elif act == "reset":
        game_state["status"] = "waiting"
        game_state["countdown"] = 120
        game_state["called"] = []
        game_state["taken"] = []
        game_state["winner"] = None
        game_state["prize"] = 0
        game_state["house_cut"] = 0
        return jsonify({"msg": "🔄 አዲስ ዙር ተጀምሯል!"})
    elif act == "timer":
        mins = int(data.get("minutes", 2))
        game_state["countdown"] = mins * 60
        return jsonify({"msg": f"⏱️ ሰዓት በ {mins} ደቂቃ ተስተካክሏል!"})
    return jsonify({"msg": "OK"})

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
