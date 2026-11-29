import io
import math
import struct
import wave

import streamlit as st

st.set_page_config(page_title="PhishGuard", page_icon="🎣", initial_sidebar_state="expanded")

# ---------- Pixel style ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');

h1, h2, h3 { font-family: 'Press Start 2P', monospace !important; line-height: 1.5 !important; }
h1 { font-size: 26px !important; }
h2 { font-size: 18px !important; }
h3 { font-size: 14px !important; }

.stButton > button {
    font-family: 'Press Start 2P', monospace !important;
    font-size: 11px !important;
    border: 4px solid #1E1B4B !important;
    border-radius: 0px !important;
    box-shadow: 4px 4px 0px #1E1B4B !important;
}
.stButton > button:active { box-shadow: 0px 0px 0px #1E1B4B !important; transform: translate(4px, 4px); }

[data-testid="stSidebar"] { border-right: 4px solid #1E1B4B; }
[data-testid="stAudio"], .stAudio { position: absolute; height: 0; overflow: hidden; opacity: 0; margin: 0; }

.px-card { background:white; color:#1E1B4B; border:4px solid #1E1B4B; box-shadow:6px 6px 0 #1E1B4B; margin:10px 0 14px 0; }
.px-head { background:#7C3AED; color:white; padding:10px 14px; font-family:'Press Start 2P', monospace; font-size:11px; }
.px-body { padding:18px; font-size:16px; line-height:1.6; }

.px-side-label { font-family:'Press Start 2P', monospace; font-size:9px; color:#7C3AED; margin-top:12px; }
.px-side-value { font-family:'Press Start 2P', monospace; font-size:16px; color:#1E1B4B; margin-top:6px; }

.px-bubble { position:relative; flex:1; background:white; color:#1E1B4B; border:4px solid #1E1B4B; box-shadow:4px 4px 0 #1E1B4B; padding:14px; font-family:'Press Start 2P', monospace; font-size:11px; line-height:1.9; }
.px-bubble::before { content:''; position:absolute; left:-16px; bottom:16px; border-style:solid; border-width:8px 12px 8px 0; border-color:transparent var(--c, #1E1B4B) transparent transparent; }

.px-phone { width:340px; max-width:100%; margin:14px auto; background:#111827; border:4px solid #1E1B4B; border-radius:26px; padding:14px 10px 12px 10px; box-shadow:6px 6px 0 #1E1B4B; }
.px-phone-top { display:flex; justify-content:center; align-items:center; gap:8px; margin-bottom:8px; }
.px-phone-speaker { width:60px; height:8px; background:#374151; border-radius:4px; }
.px-phone-cam { width:10px; height:10px; background:#374151; border-radius:50%; }
.px-phone-screen { background:white; color:#1E1B4B; min-height:260px; border:3px solid #374151; overflow:hidden; }
.px-phone-status { display:flex; justify-content:space-between; background:#F3F4F6; color:#6B7280; font-size:11px; padding:4px 8px; }
.px-phone-bar { background:#7C3AED; color:white; padding:8px 10px; font-size:14px; font-weight:bold; }
.px-phone-home { width:34px; height:34px; border:3px solid #374151; border-radius:50%; margin:10px auto 0 auto; }#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stToolbar"] { display: none; }
[data-testid="stDecoration"] { display: none; }
.block-container { padding-top: 2rem; max-width: 900px; }
</style>
""", unsafe_allow_html=True)

# ---------- All 8 levels live here ----------
levels = [
    {
        "type": "email",
        "intro": "A calm, professional email arrives. Nothing looks wrong at first... Try the 🔍 buttons below!",
        "subject": "We couldn't process your payment",
        "sender": "Netflix",
        "address": "billing@netflix.com",
        "time": "7:41 PM",
        "body": "Hi {name},<br><br>We're having some trouble with your current billing information. To keep your membership active, please update your payment method.",
        "button": "Update payment method",
        "inspect": {
            "sender": "The name says Netflix, but the REAL address is <code>billing@netflix-accounts.com</code>. Netflix's real website is netflix.com.",
            "link": "This button really goes to: <code>https://netflix-accounts.com/billing/update</code>",
        },
        "is_scam": True,
        "hints": [
            "Check the real sender with the 🔍 button. Is it exactly the company's real website?",
            "The tone is calm and polite. Does that prove it's real?",
            "What could you do instead of clicking? Open the real app or type the website yourself.",
        ],
        "explain": "The real address is 'netflix-accounts.com', a look-alike. Scammers can be calm, polite, and even use your name.",
        "lesson": "A calm tone and your name don't prove an email is real. Check the real sender and link, and go to the real site yourself.",
    },
    {
        "type": "sms",
        "intro": "This text sounds scary. But is it a scam?",
        "sender": "MyBank",
        "time": "3:20 PM",
        "messages": [
            "MyBank fraud alert: Did you spend $240.00 at TECHSTORE today? Reply YES or NO. We will never ask for your password, PIN or OTP.",
        ],
        "is_scam": False,
        "hints": [
            "Is there a link to click?",
            "Does it ask for a password, PIN or code?",
            "You can check the payment yourself by opening your real bank app.",
        ],
        "explain": "Safe! There's no link, it only asks YES or NO, and it says it will never ask for secrets. Scary doesn't always mean scam.",
        "lesson": "Scary doesn't always mean scam. Safe alerts have no link and never ask for secrets, and you can double-check in your real app.",
    },
    {
        "type": "call",
        "intro": "A friendly, professional-sounding person calls you...",
        "caller": "Unknown Caller",
        "number": "+1 555 0123",
        "lines": [
            "Hi, this is Daniel from your internet provider's technical team.",
            "Our system shows your router sending unusual traffic. It's an easy fix.",
            "Please install a free remote support app, so I can take a look at your computer for two minutes.",
        ],
        "is_scam": True,
        "hints": [
            "Did you report any problem to your provider?",
            "What can someone do once you let them control your computer?",
            "Real providers don't call out of the blue and ask you to install things.",
        ],
        "explain": "Remote-access apps give the caller full control of your computer. Real providers don't cold-call you for this.",
        "lesson": "Never install an app because someone called you. Remote access = they control your computer.",
    },
    {
        "type": "email",
        "intro": "You ordered something last week. This email looks a bit suspicious. Investigate before you decide!",
        "subject": "Your order has shipped",
        "sender": "ShopMart Orders",
        "address": "no-reply@shopmart.com",
        "time": "10:12 AM",
        "body": "Hi {name},<br><br>Good news! Your order #58213 has shipped and should arrive on Dec 2. You can track it any time from your account.",
        "button": "Track my order",
        "inspect": {
            "sender": "The real address is <code>no-reply@shopmart.com</code>, which matches ShopMart's real website, shopmart.com.",
            "link": "This button really goes to: <code>https://www.shopmart.com/orders/58213</code>",
        },
        "is_scam": False,
        "hints": [
            "Use the 🔗 button to see where the link really goes.",
            "Does the website name match the company EXACTLY?",
            "Did you actually order something recently?",
        ],
        "explain": "Safe! The sender and the link both match the real website exactly. Checking is how you tell the difference.",
        "lesson": "Don't distrust everything. Check the real sender and link, and if both match the real website, it's usually fine.",
    },
    {
        "type": "email",
        "intro": "An email from your school's exam office! It has an attachment. Open it? Investigate first!",
        "subject": "Updated December exam timetable",
        "sender": "Exam Department",
        "address": "exams@school.edu",
        "time": "6:05 AM",
        "body": "Dear {name},<br><br>Due to a change in the schedule, the December exam timetable has been updated. Please download the attached file and check your new dates carefully.",
        "button": None,
        "attachment": "Timetable_Dec.pdf",
        "inspect": {
            "sender": "The name says Exam Department, but the REAL address is <code>exams@school-timetable-update.net</code>. It is not your school's real website.",
            "attachment": "The real file name is <code>Timetable_Dec.pdf.exe</code>. An .exe is a program, not a document. Computers often hide the .exe part!",
        },
        "is_scam": True,
        "hints": [
            "Is that the address your school really uses?",
            "A PDF is a document. What kind of file is the attachment really? Use the 📎 button.",
            "Why would a timetable change come with urgency and a download?",
        ],
        "explain": "A fake sender with a hidden .exe file. Opening it could install a virus that steals your passwords.",
        "lesson": "Check the REAL file name of an attachment. A '.pdf.exe' is a program in disguise.",
    },
    {
        "type": "popup",
        "intro": "You're on a normal website when a window appears. This one looks official...",
        "title": "BROWSER UPDATE REQUIRED",
        "body": "Your version of Chrome is out of date and unsafe.<br>Download the latest update to continue browsing.",
        "button": "DOWNLOAD UPDATE",
        "is_scam": True,
        "hints": [
            "Do real browsers ask you to update from inside a website?",
            "Where do you actually update your browser? Look in its own settings.",
            "What might that downloaded file really be?",
        ],
        "explain": "Browsers update themselves through their own settings. A website pop-up pushing a download is often hiding malware.",
        "lesson": "Never download an 'update' from a pop-up on a website. Update through the app's own settings.",
    },
    {
        "type": "call",
        "intro": "You reported a wifi problem yesterday. Now your phone rings...",
        "caller": "SkyNet Broadband",
        "number": "Saved contact",
        "lines": [
            "Hello {name}, this is SkyNet Broadband calling back about the outage you reported yesterday.",
            "The fault is fixed on our side. Please restart your router and tell us if it works.",
            "No need to share any passwords or install anything. Thanks!",
        ],
        "is_scam": False,
        "hints": [
            "Who started this? Did YOU contact them first?",
            "Do they ask for money, codes or remote access?",
            "Compare it to the 'internet provider' call you saw earlier.",
        ],
        "explain": "Safe! YOU reported the problem, and they ask for nothing private. Who started the contact is a big clue.",
        "lesson": "If YOU contacted them and they ask for nothing private, it's probably fine. Ask who started the conversation.",
    },
    {
        "type": "sms",
        "intro": "BOSS LEVEL! This text is from a SAVED contact. So it must be safe, right?",
        "sender": "Aarav (saved contact)",
        "time": "5:50 PM",
        "messages": [
            "Hey! Are you free? I need a quick favor.",
            "I'm stuck in a meeting and can't call. Can you buy a $50 gift card and send me the code? I'll pay you back tonight!",
        ],
        "is_scam": True,
        "hints": [
            "A saved contact can still be hacked. Does the request sound like them?",
            "Why can't they just call?",
            "Why gift cards? Think about whether the money can be traced or taken back.",
        ],
        "explain": "Scammers hack real accounts to message friends. A gift card code is nearly impossible to trace or get back. Always call the person to confirm.",
        "lesson": "Even a saved contact can be hacked. Never send gift card codes or money before confirming by calling them.",
    },
]

INSPECT_LABELS = {"sender": "🔍 REAL SENDER", "link": "🔗 LINK TARGET", "attachment": "📎 ATTACHMENT"}

# ---------- Memory ----------
defaults = {
    "started": False, "player": "", "index": 0, "score": 0, "lives": 3,
    "hints_shown": 0, "answered": False, "correct": False, "gained": 0,
    "game_over": False, "results": [], "sound_pending": None, "inspected": [],
    "mini": False, "mini_index": 0, "mini_score": 0, "mini_answered": False, "mini_pick": None,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------- Sound effects ----------
def make_sound(freqs, dur=0.14, volume=0.35, rate=22050):
    frames = bytearray()
    for f in freqs:
        n = int(rate * dur)
        for k in range(n):
            fade = 1 - k / n
            value = int(32767 * volume * fade * math.sin(2 * math.pi * f * k / rate))
            frames += struct.pack("<h", value)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return buf.getvalue()

@st.cache_data
def get_sounds():
    return {
        "correct": make_sound([660, 880]),
        "wrong": make_sound([200, 140], dur=0.2),
        "win": make_sound([523, 659, 784, 1047], dur=0.15),
        "lose": make_sound([330, 262, 196, 131], dur=0.2),
    }

def play_pending_sound():
    key = st.session_state.sound_pending
    if key and st.session_state.get("sound_on", True):
        st.audio(get_sounds()[key], format="audio/wav", autoplay=True)
    st.session_state.sound_pending = None
# ---------- Pixel art: hero (boy/girl, changes face) and hearts ----------
def pixel_character(mood="neutral", size=6):
    if st.session_state.get("avatar_choice") == "girl":
        rows = [
            "...kkkkkk....",
            "..khhhhhhk...",
            ".khhhhhhhhkbk",
            ".khhhhhhhhkhk",
            ".khsssssshkhk",
            ".khsksskshkhk",
            ".khsrssrshkhk",
            ".khsskksshkhk",
            ".khhkkkkhhkhk",
            ".kddddddddkhk",
            ".kddwwwwddkkk",
            "kddddddddddk.",
            ".kkkkkkkkkk..",
            "...kk..kk....",
        ]
        if mood == "happy":
            rows[7] = ".khskkkkshkhk"
        elif mood == "shocked":
            rows[6] = ".khsrkkrshkhk"
    else:
        rows = [
            "...kkkkkk...",
            "..kppppppk..",
            ".kppppppppk.",
            ".kkkkkkkkkk.",
            "..kssssssk..",
            "..kskssksk..",
            "..ksrssrsk..",
            "..ksskkssk..",
            "...kkkkkk...",
            ".kppppppppk.",
            ".kppwwwwppk.",
            ".kppppppppk.",
            "..kkkkkkkk..",
            "..kkk..kkk..",
        ]
        if mood == "happy":
            rows[7] = "..kskkkksk.."
        elif mood == "shocked":
            rows[6] = "..ksrkkrsk.."
            rows[7] = "..ksskkssk.."
    colors = {"k": "#1E1B4B", "p": "#7C3AED", "s": "#FFCBA4", "w": "#FFFFFF", "r": "#F9A8D4",
              "h": "#7C2D12", "b": "#EC4899", "d": "#EC4899"}
    rects = ""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                rects += f'<rect x="{x}" y="{y}" width="1" height="1" fill="{colors[ch]}"/>'
    w = len(rows[0])
    h = len(rows)
    return f'<svg width="{w * size}" height="{h * size}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">{rects}</svg>'

def heart_svg(full=True, size=5):
    rows = [
        ".kkk.kkk.",
        "kwrrkrrrk",
        "krrrrrrrk",
        "krrrrrrrk",
        ".krrrrrk.",
        "..krrrk..",
        "...krk...",
        "....k....",
    ]
    colors = {
        "k": "#1E1B4B",
        "r": "#EF4444" if full else "#9CA3AF",
        "w": "#FCA5A5" if full else "#D1D5DB",
    }
    rects = ""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                rects += f'<rect x="{x}" y="{y}" width="1" height="1" fill="{colors[ch]}"/>'
    return f'<svg width="{9 * size}" height="{8 * size}" viewBox="0 0 9 8" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">{rects}</svg>'

def show_guide(text, color="#1E1B4B", mood="neutral"):
    html = f"""<div style="display:flex; align-items:flex-end; gap:22px; margin:16px 0;">
<div>{pixel_character(mood)}</div>
<div class="px-bubble" style="border-color:{color}; --c:{color};">{text}</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

# ---------- Side panel (Minecraft-style hearts) ----------
def render_sidebar(mood):
    lives = st.session_state.lives
    hearts = "".join(f'<span style="margin-right:6px;">{heart_svg(n < lives)}</span>' for n in range(3))
    lvl = min(st.session_state.index + 1, len(levels))
    html = f"""<div style="text-align:center;">
<div>{pixel_character(mood, 5)}</div>
<div class="px-side-label">LEVEL</div>
<div class="px-side-value">{lvl} / {len(levels)}</div>
<div class="px-side-label">LIVES</div>
<div style="margin:8px 0 6px 0;">{hearts}</div>
<div class="px-side-label">SCORE</div>
<div class="px-side-value">{st.session_state.score}</div>
</div>"""
    with st.sidebar:
        st.markdown(html, unsafe_allow_html=True)
        st.toggle("🔊 Sound", value=True, key="sound_on")

# ---------- Logos (little pixel badges) ----------
LOGOS = {
    "Netflix": ("🎬", "#111827"),
    "ShopMart Orders": ("🛒", "#F59E0B"),
    "Exam Department": ("🎓", "#0F766E"),
    "MyBank": ("🏦", "#1D4ED8"),
    "SkyNet Broadband": ("📡", "#0EA5E9"),
    "Unknown Caller": ("❓", "#6B7280"),
}

def logo_html(name, size=46):
    icon, color = LOGOS.get(name, (name[:1].upper(), "#7C3AED"))
    return (f'<div style="flex:none; width:{size}px; height:{size}px; background:{color}; color:white; '
            f'border:3px solid #1E1B4B; display:flex; align-items:center; justify-content:center; '
            f'font-size:{size // 2}px; font-weight:bold;">{icon}</div>')

# ---------- Level screens ----------
def show_email(e, name):
    body = e["body"].replace("{name}", name)
    button_html = ""
    if e["button"]:
        button_html = f'<p><span style="background:#7C3AED; color:white; padding:10px 18px; border:3px solid #1E1B4B;">{e["button"]}</span></p>'
    attach_html = ""
    if e.get("attachment"):
        attach_html = f'<p><span style="border:3px solid #1E1B4B; padding:6px 12px; background:#F3F4F6;">📎 {e["attachment"]}</span></p>'
    html = f"""<div class="px-card">
<div class="px-head">📥 INBOX</div>
<div class="px-body">
<h3 style="margin:0 0 12px 0; font-family:sans-serif !important; font-size:20px !important;">{e["subject"]}</h3>
<div style="display:flex; align-items:center; gap:12px; color:#6B7280; margin-bottom:10px;">{logo_html(e["sender"])}<div><b>{e["sender"]}</b><br>to me · {e["time"]}</div></div>
<hr>
<p>{body}</p>
{button_html}
{attach_html}
</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

def show_sms(e, name):
    bubbles = ""
    for m in e["messages"]:
        bubbles += f'<div style="background:#E5E7EB; color:#111827; border:3px solid #1E1B4B; border-radius:12px 12px 12px 0; padding:8px 12px; margin:8px 24px 8px 0; font-size:14px; line-height:1.5;">{m}</div>'
    html = f"""<div class="px-phone">
<div class="px-phone-top"><div class="px-phone-cam"></div><div class="px-phone-speaker"></div></div>
<div class="px-phone-screen">
<div class="px-phone-status"><span>{e["time"]}</span><span>📶 🔋</span></div>
<div class="px-phone-bar" style="display:flex; align-items:center; gap:8px;">‹ {logo_html(e["sender"], 28)} {e["sender"]}</div>
<div style="padding:10px;">
{bubbles}
<div style="color:#9CA3AF; font-size:12px; text-align:center;">Text message</div>
</div>
</div>
<div class="px-phone-home"></div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

def show_call(e, name):
    lines = ""
    for l in e["lines"]:
        text = l.replace("{name}", name)
        lines += f'<div style="background:#312E81; border:3px solid #A5B4FC; border-radius:10px; padding:8px 12px; margin:8px 0; font-size:14px; line-height:1.5;">🗣️ {text}</div>'
    html = f"""<div class="px-phone">
<div class="px-phone-top"><div class="px-phone-cam"></div><div class="px-phone-speaker"></div></div>
<div class="px-phone-screen" style="background:#1E1B4B; color:white;">
<div class="px-phone-status" style="background:#111827; color:#A5B4FC;"><span>Incoming call</span><span>📶 🔋</span></div>
<div style="text-align:center; padding:14px 10px 4px 10px;">
<div style="display:flex; justify-content:center; margin-bottom:6px;">{logo_html(e["caller"], 56)}</div>
<div style="font-size:18px;"><b>{e["caller"]}</b></div>
<div style="color:#A5B4FC; font-size:13px;">{e["number"]}</div>
</div>
<div style="padding:6px 10px;">
{lines}
</div>
<div style="display:flex; justify-content:space-around; padding:10px 0 14px 0; font-size:26px;"><span>🔴</span><span>🟢</span></div>
</div>
<div class="px-phone-home"></div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

def show_popup(e, name):
    html = f"""<div class="px-card" style="border-color:#B91C1C;">
<div class="px-head" style="background:#DC2626;">⚠️ {e["title"]} ⚠️</div>
<div class="px-body" style="text-align:center;">
<p style="font-size:18px;"><b>{e["body"]}</b></p>
<p><span style="background:#DC2626; color:white; padding:10px 18px; border:3px solid #1E1B4B;">{e["button"]}</span></p>
</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

def show_level(e, name):
    if e["type"] == "email":
        show_email(e, name)
    elif e["type"] == "sms":
        show_sms(e, name)
    elif e["type"] == "call":
        show_call(e, name)
    else:
        show_popup(e, name)

# ---------- Evidence board (investigation tools) ----------
def show_evidence(e):
    items = [k for k in e.get("inspect", {}) if k in st.session_state.inspected]
    if not items:
        return
    rows = ""
    for k in items:
        rows += f'<div style="margin:8px 0; word-break:break-word;"><b>{INSPECT_LABELS[k]}</b><br>{e["inspect"][k]}</div>'
    html = f"""<div class="px-card" style="border-color:#0F766E;">
<div class="px-head" style="background:#0F766E;">🔎 EVIDENCE BOARD</div>
<div class="px-body" style="font-size:15px;">
{rows}
</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)

# ---------- Red flags recap ----------
def show_recap():
    rows = ""
    for idx, ok in st.session_state.results:
        lv = levels[idx]
        icon = "✅" if ok else "❌"
        kind = "SCAM" if lv["is_scam"] else "SAFE"
        rows += f'<div style="border-bottom:2px dashed #C4B5FD; padding:8px 0;">{icon} <b>Level {idx + 1} · {lv["type"].upper()} · {kind}</b><br>🚩 {lv["lesson"]}</div>'
    html = f"""<div class="px-card">
<div class="px-head">🚩 YOUR CASE FILE</div>
<div class="px-body" style="font-size:15px;">{rows}</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)
# ---------- Game actions ----------
def use_hint():
    st.session_state.hints_shown += 1

def inspect_item(key):
    if key not in st.session_state.inspected:
        st.session_state.inspected.append(key)

def check_answer(said_scam):
    e = levels[st.session_state.index]
    st.session_state.answered = True
    st.session_state.correct = (said_scam == e["is_scam"])
    st.session_state.results.append((st.session_state.index, st.session_state.correct))
    if st.session_state.correct:
        points = max(10 - 2 * st.session_state.hints_shown, 4)
        st.session_state.gained = points
        st.session_state.score += points
        st.session_state.sound_pending = "correct"
    else:
        st.session_state.gained = 0
        st.session_state.lives -= 1
        st.session_state.sound_pending = "wrong"

def next_level():
    if st.session_state.lives <= 0:
        st.session_state.game_over = True
        st.session_state.sound_pending = "lose"
    else:
        st.session_state.index += 1
        if st.session_state.index >= len(levels):
            st.session_state.sound_pending = "win"
    st.session_state.answered = False
    st.session_state.hints_shown = 0
    st.session_state.inspected = []

def restart():
    st.session_state.index = 0
    st.session_state.score = 0
    st.session_state.lives = 3
    st.session_state.hints_shown = 0
    st.session_state.answered = False
    st.session_state.game_over = False
    st.session_state.results = []
    st.session_state.sound_pending = None
    st.session_state.inspected = []

# ---------- Mini game: Link Detective ----------
mini_rounds = [
    {
        "brand": "StreamBox",
        "options": ["https://streambox.com.account-verify.net", "https://www.streambox.com/account", "https://streambox-billing.com"],
        "answer": 1,
        "explain": "The real website name is the part right before the first single slash. In A that is account-verify.net, with 'streambox.com' as a decoy at the front. C is a look-alike.",
    },
    {
        "brand": "MyBank",
        "options": ["https://mybank.secure-login.com", "https://mybank.com-verify.net/login", "https://secure.mybank.com/login"],
        "answer": 2,
        "explain": "secure.mybank.com is a page of mybank.com. In A the real site is secure-login.com, and in B it is com-verify.net. Those belong to someone else.",
    },
    {
        "brand": "ShopMart",
        "options": ["https://www.shopmart.com/orders", "https://www.shopmaart.com/orders", "https://www.sh0pmart.com/orders"],
        "answer": 0,
        "explain": "B has an extra 'a', and C uses a zero instead of the letter 'o'. Look-alike spellings are everywhere, so read letter by letter.",
    },
    {
        "brand": "your school",
        "options": ["https://school-edu.com/exams", "https://portal.school.edu/exams", "https://school.edu.exam-portal.net"],
        "answer": 1,
        "explain": "The real address ends in school.edu. A swaps the dot for a dash, and C is really exam-portal.net with the school name as a decoy.",
    },
    {
        "brand": "SkyNet Broadband",
        "options": ["https://skynet.com@pay-now.net/bill", "https://skynet-pay.help/bill", "https://pay.skynet.com/bill"],
        "answer": 2,
        "explain": "In A, everything before the @ is ignored, so it really goes to pay-now.net. This is a sneaky trick! B is a look-alike.",
    },
]

def mini_open():
    st.session_state.mini = True
    st.session_state.mini_index = 0
    st.session_state.mini_score = 0
    st.session_state.mini_answered = False
    st.session_state.mini_pick = None

def mini_close():
    st.session_state.mini = False

def mini_choose(k):
    r = mini_rounds[st.session_state.mini_index]
    st.session_state.mini_answered = True
    st.session_state.mini_pick = k
    if k == r["answer"]:
        st.session_state.mini_score += 1
        st.session_state.sound_pending = "correct"
    else:
        st.session_state.sound_pending = "wrong"

def mini_next():
    st.session_state.mini_index += 1
    st.session_state.mini_answered = False
    st.session_state.mini_pick = None
    if st.session_state.mini_index >= len(mini_rounds):
        st.session_state.sound_pending = "win"

def show_mini():
    total = len(mini_rounds)
    i = st.session_state.mini_index
    letters = ["A", "B", "C"]

    st.title("PhishGuard 🎣")
    st.subheader("🕵️ LINK DETECTIVE")
    play_pending_sound()

    if i >= total:
        st.balloons()
        st.metric("Your detective score", f"{st.session_state.mini_score} / {total}")
        if st.session_state.mini_score >= 4:
            show_guide("Top detective! You can read links like a pro.", "#16A34A", "happy")
        else:
            show_guide("Good try! Links are tricky. Play again and read each one from the RIGHT side of the website name.", "#1E1B4B", "neutral")
        st.button("🔄 PLAY AGAIN", on_click=mini_open)
        st.button("⬅️ BACK", on_click=mini_close)
        return

    r = mini_rounds[i]
    st.progress(i / total)
    st.caption(f"ROUND {i + 1} of {total}  ·  Score: {st.session_state.mini_score}")
    st.caption("💡 Tip: the real website name is the part just before the first single '/'.")
    show_guide(f"Which link is the REAL {r['brand']} website?")

    rows = ""
    for n, link in enumerate(r["options"]):
        rows += f'<div style="margin:12px 0; word-break:break-all; font-family:monospace; font-size:15px;"><b>{letters[n]}</b> &nbsp; {link}</div>'
    st.markdown(
        f'<div class="px-card"><div class="px-head">🔗 PICK ONE</div><div class="px-body">{rows}</div></div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(3)
    for n, col in enumerate(cols):
        with col:
            st.button(letters[n], key=f"mini_{i}_{n}", on_click=mini_choose, args=(n,),
                      use_container_width=True, disabled=st.session_state.mini_answered)

    if st.session_state.mini_answered:
        if st.session_state.mini_pick == r["answer"]:
            show_guide(f"✅ Got it!<br><br>{r['explain']}", "#16A34A", "happy")
        else:
            show_guide(f"❌ Not quite. The real one was {letters[r['answer']]}.<br><br>{r['explain']}", "#DC2626", "shocked")
        label = "NEXT ROUND ➡️" if i + 1 < total else "🏆 SEE RESULT"
        st.button(label, type="primary", on_click=mini_next)

    st.button("⬅️ BACK", on_click=mini_close)

# ---------- Mini game screen ----------
if st.session_state.mini:
    show_mini()

# ---------- Screen 1: Start screen ----------
elif not st.session_state.started:
    st.title("PhishGuard 🎣")
    st.subheader("Choose your hero")

    if "avatar_choice" not in st.session_state:
        st.session_state.avatar_choice = "boy"

    def switch_hero():
        st.session_state.avatar_choice = "girl" if st.session_state.avatar_choice == "boy" else "boy"

    hero_name = "GIRL" if st.session_state.avatar_choice == "girl" else "BOY"

    left, middle, right = st.columns([1, 2, 1])
    with left:
        st.button("◀", on_click=switch_hero, key="hero_left", use_container_width=True)
    with middle:
        st.markdown(
            f'<div style="text-align:center;">{pixel_character("happy", 12)}<div class="px-side-label">{hero_name}</div></div>',
            unsafe_allow_html=True,
        )
    with right:
        st.button("▶", on_click=switch_hero, key="hero_right", use_container_width=True)

    show_guide("Hi! I'm Guard. Scammers are everywhere and I need a hero!<br><br>Spot the fakes in 8 levels.<br>❤️ You have 3 lives.<br>🔎 Investigating is free.<br>➕ Hints cost 2 points each.", mood="happy")
    name = st.text_input("Enter your name to begin:")

    st.button("🕵️ MINI GAME", on_click=mini_open)
    if st.button("🚀 START", type="primary"):
        if name.strip() == "":
            st.warning("Please type your name first!")
        else:
            st.session_state.player = name.strip()
            st.session_state.started = True
            st.rerun()

# ---------- Screen 2: The game ----------
else:
    i = st.session_state.index
    total = len(levels)
    max_score = total * 10
    score = st.session_state.score

    if st.session_state.game_over:
        mood = "shocked"
    elif i >= total:
        mood = "happy"
    elif st.session_state.answered:
        mood = "happy" if st.session_state.correct else "shocked"
    else:
        mood = "neutral"

    render_sidebar(mood)
    play_pending_sound()

    st.title("PhishGuard 🎣")

    # ----- Game over -----
    if st.session_state.game_over:
        st.subheader("GAME OVER 💀")
        st.metric("Your score", f"{score} / {max_score}")
        st.markdown("<div style='text-align:center; font-size:120px;'>😭</div>", unsafe_allow_html=True)
        show_guide("You ran out of lives! Scammers are sneaky. Try again, and use the 🔎 investigation buttons!", "#DC2626", "shocked")
        show_recap()
        st.button("🔄 TRY AGAIN", on_click=restart)

    # ----- Finished all levels -----
    elif i >= total:
        st.balloons()
        st.subheader(f"Well done, {st.session_state.player}! 🏆")
        st.metric("Your security score", f"{score} / {max_score}")

        if score >= max_score * 0.7:
            meme, msg = "😎", "Amazing! You're a scam-spotting pro."
        elif score >= max_score * 0.4:
            meme, msg = "🙂", "Nice work! Play again to score even higher."
        else:
            meme, msg = "😭", "You survived, but scammers nearly got you. Try again!"

        st.markdown(f"<div style='text-align:center; font-size:120px;'>{meme}</div>", unsafe_allow_html=True)
        show_guide(msg, "#16A34A", "happy")
        show_recap()
        st.button("🔄 PLAY AGAIN", on_click=restart)
        st.button("🕵️ BONUS: LINK DETECTIVE", on_click=mini_open)

    # ----- Still playing -----
    else:
        e = levels[i]
        shown = st.session_state.hints_shown

        st.progress(i / total)
        st.caption(f"LEVEL {i + 1} of {total}")

        show_level(e, st.session_state.player)
        show_evidence(e)

        if st.session_state.answered:
            if st.session_state.correct:
                show_guide(f"✅ NICE CATCH! +{st.session_state.gained} pts<br><br>{e['explain']}", "#16A34A", "happy")
            else:
                show_guide(f"❌ OOPS! You lost a life.<br><br>{e['explain']}", "#DC2626", "shocked")
        else:
            text = e["intro"]
            for h in e["hints"][:shown]:
                text += f"<br><br>➕ {h}"
            show_guide(text, "#1E1B4B", "neutral")

        # Investigation buttons (free!)
        inspect = e.get("inspect", {})
        if inspect:
            st.caption("🔎 Investigate (free):")
            cols = st.columns(len(inspect))
            for col, key in zip(cols, inspect):
                with col:
                    st.button(
                        INSPECT_LABELS[key],
                        key=f"inspect_{i}_{key}",
                        on_click=inspect_item,
                        args=(key,),
                        use_container_width=True,
                        disabled=st.session_state.answered or key in st.session_state.inspected,
                    )

        st.button(
            f"➕ HINT ({shown}/{len(e['hints'])})  -2 pts",
            on_click=use_hint,
            use_container_width=True,
            disabled=st.session_state.answered or shown >= len(e["hints"]),
        )

        col1, col2 = st.columns(2)
        with col1:
            st.button("🚨 SCAM", type="primary", use_container_width=True,
                      on_click=check_answer, args=(True,), disabled=st.session_state.answered)
        with col2:
            st.button("✅ SAFE", use_container_width=True,
                      on_click=check_answer, args=(False,), disabled=st.session_state.answered)

        if st.session_state.answered:
            if st.session_state.lives <= 0:
                label = "💀 SEE RESULT"
            elif i + 1 < total:
                label = "NEXT LEVEL ➡️"
            else:
                label = "🏆 FINISH"
            st.button(label, type="primary", on_click=next_level)
