"""
ui_components.py
Builds the HTML/CSS pieces of the interface (cards, score rings, skill chips...).
Everything is pure CSS: no JavaScript and no external files.

SECURITY: skill names come from uploaded resumes, which are untrusted.
Every piece of resume text goes through html.escape() before it is shown.
"""

from html import escape

# Icon and colors for each field of work (keys match "domains" in skills_database.json)
FIELD_STYLE = {
    "Software & IT":               ("💻", "#E7EEFF", "#3451D1"),
    "Business & Finance":          ("💼", "#FFF3DB", "#B26A00"),
    "Shop, Retail & Hospitality":  ("🛒", "#FFE8F0", "#C2255C"),
    "Medical & Healthcare":        ("🩺", "#DDF7EC", "#0B8A5F"),
    "Civil & Construction":        ("🏗️", "#FFEDD5", "#C2410C"),
    "Mechanical & Electrical":     ("⚙️", "#E9ECEF", "#495057"),
    "Education, Creative & Other": ("🎓", "#F0E8FF", "#7A3FD1"),
}
DEFAULT_FIELD = ("🧩", "#EEF2FF", "#4C6EF5")


def field_style(name):
    return FIELD_STYLE.get(name, DEFAULT_FIELD)


CSS = """
<style>
@property --n { syntax: '<integer>'; inherits: true; initial-value: 0; }

:root { --brand: #6C5CE7; --brand2: #4C6EF5; --ink: #1F2430; --muted: #6B7280;
        --line: #E6E8F2; --card: #FFFFFF; --ease: cubic-bezier(.2,.7,.2,1); }

html { scroll-behavior: smooth; }
.stApp { background:
    radial-gradient(900px 500px at 8% -5%, rgba(108,92,231,.10), transparent 60%),
    radial-gradient(800px 480px at 98% 4%, rgba(59,201,219,.12), transparent 60%), #F6F7FC; }
.stApp, .stApp p, .stApp label { font-family: "Segoe UI Variable", "Segoe UI", Inter, system-ui, -apple-system, Roboto, sans-serif; }
::selection { background: rgba(108,92,231,.25); }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1180px; }

/* ---------- animations ---------- */
@keyframes fadeUp   { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: none; } }
@keyframes pop      { from { opacity: 0; transform: scale(.6); } 70% { transform: scale(1.08); } to { opacity: 1; transform: scale(1); } }
@keyframes grow     { to { --n: var(--target); } }
@keyframes barfill  { from { width: 0; } }
@keyframes shimmer  { 0% { background-position: 0% 50%; } 100% { background-position: 200% 50%; } }
@keyframes floaty   { 0%,100% { transform: translate(0,0) scale(1); } 50% { transform: translate(14px,-16px) scale(1.06); } }
@keyframes sweep    { from { background-position: -400px 0; } to { background-position: 400px 0; } }
@keyframes confetti { 0% { transform: translateY(-20px) rotate(0); opacity: 0; } 12% { opacity: 1; }
                      100% { transform: translateY(300px) rotate(540deg); opacity: 0; } }
@keyframes pulse    { 0%,100% { box-shadow: 0 0 0 0 rgba(18,184,134,.45); } 50% { box-shadow: 0 0 0 8px rgba(18,184,134,0); } }

/* ---------- hero ---------- */
.hero { position: relative; overflow: hidden; border-radius: 28px; padding: 44px 46px 38px; color: #fff;
        background: linear-gradient(125deg, #5B4BDB 0%, #4C6EF5 38%, #22B8CF 72%, #5B4BDB 100%); background-size: 300% 100%;
        animation: fadeUp .8s var(--ease) both, shimmer 16s linear infinite;
        box-shadow: 0 24px 50px rgba(76, 110, 245, .30); }
.hero h1 { margin: 0 0 10px 0; font-size: 2.6rem; font-weight: 800; letter-spacing: -.02em; color: #fff;
           text-shadow: 0 4px 22px rgba(0,0,0,.18); position: relative; }
.hero p  { margin: 0; font-size: 1.1rem; opacity: .94; max-width: 720px; color: #fff; position: relative; line-height: 1.55; }
.hero .badges { margin-top: 20px; display: flex; flex-wrap: wrap; gap: 10px; position: relative; }
.hero .badge { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.34);
               padding: 7px 15px; border-radius: 999px; font-size: .85rem; backdrop-filter: blur(6px); }
.hero .stats { margin-top: 24px; display: flex; flex-wrap: wrap; gap: 14px; position: relative; }
.hero .stat-pill { background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28); border-radius: 18px;
                   padding: 12px 20px; backdrop-filter: blur(8px); min-width: 120px; }
.hero .stat-pill b { display: block; font-size: 1.65rem; line-height: 1.1; }
.hero .stat-pill span { font-size: .8rem; opacity: .9; }
.hero .orb { position: absolute; border-radius: 50%; filter: blur(2px); background: rgba(255,255,255,.14); animation: floaty 9s ease-in-out infinite; }
.hero .o1 { right: -50px; top: -60px; width: 250px; height: 250px; }
.hero .o2 { right: 170px; bottom: -80px; width: 150px; height: 150px; animation-delay: 2s; }
.hero .o3 { right: 40%; top: -40px; width: 90px; height: 90px; animation-delay: 4s; background: rgba(255,255,255,.10); }

/* ---------- section titles and cards ---------- */
.section-title { font-size: 1.3rem; font-weight: 800; color: var(--ink); margin: 30px 0 12px 0; letter-spacing: -.01em;
                 display: flex; align-items: center; gap: 10px; animation: fadeUp .6s var(--ease) both; }
.section-title::before { content: ""; width: 6px; height: 24px; border-radius: 4px; background: linear-gradient(var(--brand), var(--brand2)); }
.card { position: relative; background: var(--card); border: 1px solid var(--line); border-radius: 22px; padding: 22px;
        box-shadow: 0 8px 26px rgba(31, 36, 48, .06); animation: fadeUp .75s var(--ease) both;
        transition: transform .25s var(--ease), box-shadow .25s var(--ease), border-color .25s ease; height: 100%; box-sizing: border-box; overflow: hidden; }
.card:hover { transform: translateY(-4px); box-shadow: 0 18px 38px rgba(76, 90, 160, .16); border-color: #D9DCF5; }
.card-title { font-weight: 800; color: var(--ink); margin-bottom: 12px; font-size: 1.02rem; }
.center { text-align: center; }
.muted { color: var(--muted); font-size: .92rem; line-height: 1.5; }

/* ---------- how it works ---------- */
.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 8px; }
.step { text-align: left; }
.step .num { width: 40px; height: 40px; border-radius: 13px; display: grid; place-items: center; color: #fff; font-weight: 800;
             background: linear-gradient(135deg, var(--brand), var(--brand2)); box-shadow: 0 8px 18px rgba(108,92,231,.35); margin-bottom: 14px; }
.step h4 { margin: 0 0 6px 0; color: var(--ink); font-size: 1.05rem; }
.step p { margin: 0; color: var(--muted); font-size: .92rem; line-height: 1.5; }
@media (max-width: 800px) { .steps { grid-template-columns: 1fr; } }

/* ---------- loading skeleton ---------- */
.skeleton-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 10px; }
.sk { height: 190px; border-radius: 22px; border: 1px solid var(--line);
      background: linear-gradient(90deg, #F1F3FA 25%, #FFFFFF 50%, #F1F3FA 75%); background-size: 800px 100%;
      animation: sweep 1.3s linear infinite; }
.sk-label { text-align: center; color: var(--muted); margin-top: 14px; font-weight: 600; }

/* ---------- counting numbers ---------- */
.count { --n: 0; animation: grow 1.7s var(--ease) .2s forwards; counter-reset: c var(--n); }
.count::before { content: counter(c); }

/* ---------- score ring ---------- */
.ring { --n: 0; position: relative; width: 176px; height: 176px; border-radius: 50%; margin: 6px auto 16px auto;
        display: grid; place-items: center;
        background: conic-gradient(from 0deg, color-mix(in srgb, var(--color) 55%, white), var(--color) calc(var(--n) * 1%), #EDEFF7 0);
        box-shadow: 0 12px 30px color-mix(in srgb, var(--color) 32%, transparent);
        animation: grow 1.7s var(--ease) .2s forwards; }
.ring::before { content: ""; position: absolute; inset: 15px; border-radius: 50%; background: #fff; box-shadow: inset 0 2px 8px rgba(31,36,48,.06); }
.ring .num { position: relative; font-size: 2.7rem; font-weight: 800; color: var(--ink); line-height: 1; text-align: center; }
.ring .unit { display: block; font-size: .8rem; font-weight: 600; color: var(--muted); margin-top: 4px; }
.pill { display: inline-block; padding: 6px 16px; border-radius: 999px; font-weight: 800; font-size: .88rem; }
.confetti { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
.confetti i { position: absolute; top: 0; width: 8px; height: 14px; border-radius: 2px; opacity: 0; animation: confetti 2.6s ease-out 1.2s both; }

/* ---------- stat cards ---------- */
.stat { display: flex; align-items: center; gap: 16px; }
.stat .icon { width: 54px; height: 54px; border-radius: 17px; display: grid; place-items: center; font-size: 1.55rem; }
.stat .value { font-size: 2.05rem; font-weight: 800; color: var(--ink); line-height: 1; }
.stat .label { color: var(--muted); font-size: .9rem; margin-top: 4px; }

/* ---------- skill chips ---------- */
.chips { display: flex; flex-wrap: wrap; gap: 9px; }
.chip { padding: 7px 15px; border-radius: 999px; font-weight: 700; font-size: .9rem;
        animation: pop .5s var(--ease) both; transition: transform .18s ease, box-shadow .18s ease; cursor: default; }
.chip:hover { transform: translateY(-3px) scale(1.06); box-shadow: 0 8px 18px rgba(31,36,48,.12); }
.chip.tech    { background: #E7EEFF; color: #3451D1; }
.chip.soft    { background: #F0E8FF; color: #7A3FD1; }
.chip.matched { background: #DDF7EC; color: #0B8A5F; }
.chip.missing { background: #FFE6E6; color: #C92A2A; }

/* ---------- field tiles ---------- */
.field-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; }
.tile { border-radius: 18px; padding: 16px 18px; animation: fadeUp .7s var(--ease) both; transition: transform .2s var(--ease); }
.tile:hover { transform: translateY(-3px); }
.tile .ticon { font-size: 1.6rem; }
.tile .tname { font-weight: 800; margin-top: 6px; }
.tile .tcount { font-size: .85rem; opacity: .8; margin: 2px 0 10px 0; }

/* ---------- breakdown bars ---------- */
.bar-row { margin: 13px 0; }
.bar-head { display: flex; justify-content: space-between; font-size: .9rem; color: var(--ink); margin-bottom: 6px; font-weight: 700; }
.bar-track { height: 11px; background: #EDEFF7; border-radius: 99px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 99px; animation: barfill 1.5s var(--ease) .3s both; background: linear-gradient(90deg, var(--brand), var(--brand2)); }

/* ---------- experience ---------- */
.xhead, .xrow { display: grid; grid-template-columns: 1.7fr 1fr 1fr 1.1fr; gap: 10px; align-items: center; padding: 11px 4px; }
.xhead { font-size: .76rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); border-bottom: 1px solid var(--line); }
.xrow { border-bottom: 1px solid #F1F2F8; animation: fadeUp .55s var(--ease) both; font-size: .94rem; color: var(--ink); }
.xrow:last-child { border-bottom: none; }
.xrow .skill { font-weight: 700; }
.status { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: .8rem; font-weight: 800; justify-self: start; }
.status.meets   { background: #DDF7EC; color: #0B8A5F; }
.status.short   { background: #FFF1D6; color: #B26A00; }
.status.unknown { background: #EEF0F6; color: #5B6275; }
.status.missing { background: #FFE6E6; color: #C92A2A; }
.level { display: inline-block; margin-top: 14px; padding: 7px 17px; border-radius: 999px; font-weight: 800;
         background: linear-gradient(135deg, #6C5CE7, #4C6EF5); color: #fff; box-shadow: 0 8px 18px rgba(108,92,231,.3); }

.done-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; background: #fff; border: 1px solid var(--line);
            border-radius: 18px; padding: 14px 20px; margin: 26px 0 4px 0; animation: fadeUp .6s var(--ease) both;
            box-shadow: 0 8px 22px rgba(31,36,48,.05); }
.done-bar .dot { width: 12px; height: 12px; border-radius: 50%; background: #12B886; animation: pulse 2s infinite; }
.done-bar b { color: var(--ink); }
.tip { margin-top: 18px; background: #FFF9E6; border: 1px solid #FFE08A; color: #7A5B00; border-radius: 16px;
       padding: 15px 20px; animation: fadeUp .8s var(--ease) both; }
.footer-note { text-align: center; color: var(--muted); font-size: .85rem; margin-top: 40px; }

/* ---------- Streamlit widgets ---------- */
div.stButton > button, div.stDownloadButton > button {
    background: linear-gradient(135deg, #6C5CE7, #4C6EF5); border: none; border-radius: 16px; padding: .8rem 2.2rem; font-weight: 800;
    transition: transform .2s var(--ease), box-shadow .2s var(--ease); box-shadow: 0 12px 26px rgba(108, 92, 231, .36); }
div.stButton > button p, div.stDownloadButton > button p { color: #fff; font-size: 1.05rem; }
div.stButton > button:hover, div.stDownloadButton > button:hover { transform: translateY(-3px); box-shadow: 0 18px 34px rgba(108, 92, 231, .46); }
div.stButton > button { width: 100%; }
div.stButton > button:active, div.stDownloadButton > button:active { transform: translateY(0) scale(.98); }
.st-key-upload_box, .st-key-job_box { background: #fff; border: 1px solid var(--line) !important; border-radius: 24px !important;
    padding: 8px 10px; box-shadow: 0 10px 28px rgba(31,36,48,.06); transition: box-shadow .25s var(--ease), border-color .25s ease; }
.st-key-upload_box:hover, .st-key-job_box:hover { box-shadow: 0 18px 38px rgba(76,90,160,.15); border-color: #D2D6F7 !important; }
section[data-testid="stFileUploaderDropzone"] { border: 2px dashed #8E82F0; border-radius: 18px; background: #FAFAFF;
                                                transition: background .25s ease, transform .25s var(--ease), border-color .25s ease; }
section[data-testid="stFileUploaderDropzone"]:hover { background: #F2F0FF; transform: scale(1.012); border-color: #6C5CE7; }
textarea { border-radius: 14px !important; transition: box-shadow .2s ease, border-color .2s ease !important; }
textarea:focus { border-color: #6C5CE7 !important; box-shadow: 0 0 0 3px rgba(108,92,231,.18) !important; }
div[data-baseweb="tab-list"] { gap: 8px; background: #fff; padding: 6px; border-radius: 18px; border: 1px solid var(--line);
                               box-shadow: 0 8px 22px rgba(31,36,48,.05); }
button[data-baseweb="tab"] { border-radius: 13px; padding: 10px 20px; font-weight: 700; transition: background .2s ease, transform .2s ease; }
button[data-baseweb="tab"]:hover { background: #F3F2FF; transform: translateY(-1px); }
button[data-baseweb="tab"][aria-selected="true"] { background: linear-gradient(135deg, #6C5CE7, #4C6EF5); }
button[data-baseweb="tab"][aria-selected="true"] p { color: #fff; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display: none; }
div[data-testid="stExpander"] { border-radius: 16px; border: 1px solid var(--line); background: #fff; }
::-webkit-scrollbar { width: 10px; } ::-webkit-scrollbar-thumb { background: #CFD3F0; border-radius: 99px; }

@media (prefers-reduced-motion: reduce) {
  * { animation-duration: .01ms !important; animation-delay: 0s !important; scroll-behavior: auto !important; }
}
</style>
"""


def one_line(html):
    """Streamlit's Markdown breaks HTML that has blank lines, so join the lines."""
    return " ".join(line.strip() for line in html.splitlines() if line.strip())


def css_html():
    return one_line(CSS)


def hero_html(skill_count=0, field_count=0):
    return one_line(f"""
    <div class="hero">
      <div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div>
      <h1>📄 AI Resume Skill Extractor</h1>
      <p>Upload a resume, paste a job description, and get the skills, experience,
      job match and a resume score. Works for software, medical, business, engineering and shop jobs.
      Powered by a neural network trained from scratch.</p>
      <div class="stats">
        <div class="stat-pill"><b>{int(skill_count)}</b><span>skills known</span></div>
        <div class="stat-pill"><b>{int(field_count)}</b><span>fields of work</span></div>
        <div class="stat-pill"><b>0</b><span>files stored</span></div>
      </div>
    </div>""")


def section_title_html(text):
    return f'<div class="section-title">{escape(text)}</div>'


def how_it_works_html():
    steps = [("1", "Upload a resume", "Drop a PDF or DOCX file up to 5 MB. It is read in memory and never saved."),
             ("2", "Add the job (optional)", "Paste the job requirements to see matched skills, missing skills and experience needed."),
             ("3", "Get your results", "See the resume score, skills by field, experience found and a match percentage.")]
    cards = "".join(
        f'<div class="card step" style="animation-delay:{i * 120}ms;"><div class="num">{n}</div>'
        f'<h4>{escape(t)}</h4><p>{escape(d)}</p></div>' for i, (n, t, d) in enumerate(steps))
    return f'<div class="steps">{cards}</div>'


def skeleton_html():
    return one_line("""
    <div class="skeleton-grid"><div class="sk"></div><div class="sk"></div><div class="sk"></div></div>
    <div class="sk-label">🧠 The AI is reading the resume...</div>""")


def done_bar_html(filename, level):
    level_part = f'<span class="pill" style="background:#EEF2FF;color:#4C6EF5;">{escape(level)}</span>' if level else ""
    return one_line(f"""
    <div class="done-bar"><span class="dot"></span><span><b>Analysis complete</b> for
    {escape(filename)}</span>{level_part}</div>""")


def ring_html(value, title, subtitle, color, unit, celebrate=False):
    """Animated circular gauge. value is 0-100. celebrate adds confetti."""
    value = max(0, min(100, int(value)))
    confetti = ""
    if celebrate:
        palette = ["#6C5CE7", "#12B886", "#F59F00", "#4C6EF5", "#F03E3E", "#22B8CF"]
        pieces = "".join(
            f'<i style="left:{(i * 37) % 96 + 2}%;background:{palette[i % 6]};'
            f'animation-delay:{1.2 + (i % 7) * 0.12:.2f}s;"></i>' for i in range(26))
        confetti = f'<div class="confetti">{pieces}</div>'
    return one_line(f"""
    <div class="card center">{confetti}
      <div class="card-title">{escape(title)}</div>
      <div class="ring" style="--target:{value};--color:{color};">
        <div class="num"><span class="count" style="--target:{value};"></span>
        <span class="unit">{escape(unit)}</span></div>
      </div>
      <span class="pill" style="background:{color}22;color:{color};">{escape(subtitle)}</span>
    </div>""")


def stat_card_html(value, label, icon, tint):
    return one_line(f"""
    <div class="card stat">
      <div class="icon" style="background:{tint};">{icon}</div>
      <div><div class="value"><span class="count" style="--target:{int(value)};"></span></div>
      <div class="label">{escape(label)}</div></div>
    </div>""")


def chips_html(skills, kind, empty_text="None found.", domain_of=None):
    """kind: tech, soft, matched or missing. Technical chips take their field's color."""
    if not skills:
        return f'<div class="muted">{escape(empty_text)}</div>'
    chips = []
    for index, skill in enumerate(skills):
        style, title = f"animation-delay:{index * 55}ms;", ""
        field = (domain_of or {}).get(skill)
        if field and kind in ("tech", "matched"):
            icon, background, color = field_style(field)
            if kind == "tech":
                style += f"background:{background};color:{color};"
            title = f' title="{escape(field)}"'
        chips.append(f'<span class="chip {kind}"{title} style="{style}">{escape(skill)}</span>')
    return f'<div class="chips">{"".join(chips)}</div>'


def card_html(title, inner_html):
    return one_line(f'<div class="card"><div class="card-title">{escape(title)}</div>{inner_html}</div>')


def fields_html(fields):
    """fields: [(field_name, skill_count)] biggest first."""
    if not fields:
        return '<div class="muted">No field could be detected.</div>'
    total = sum(count for _, count in fields) or 1
    tiles = []
    for index, (name, count) in enumerate(fields):
        icon, background, color = field_style(name)
        percent = round(count / total * 100)
        tiles.append(
            f'<div class="tile" style="background:{background};animation-delay:{index * 90}ms;">'
            f'<div class="ticon">{icon}</div><div class="tname" style="color:{color};">{escape(name)}</div>'
            f'<div class="tcount" style="color:{color};">{int(count)} skill{"" if count == 1 else "s"}</div>'
            f'<div class="bar-track" style="background:rgba(255,255,255,.7);"><div class="bar-fill" '
            f'style="width:{percent}%;background:{color};"></div></div></div>')
    return f'<div class="field-grid">{"".join(tiles)}</div>'


def breakdown_html(rows):
    """rows: list of (label, points, max_points)."""
    out = []
    for label, points, maximum in rows:
        percent = 0 if maximum == 0 else round(points / maximum * 100)
        out.append(
            f'<div class="bar-row"><div class="bar-head"><span>{escape(label)}</span>'
            f'<span>{points:g} / {maximum}</span></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{percent}%;"></div></div></div>')
    return card_html("How your score is calculated", "".join(out)
                     + '<div class="muted" style="margin-top:14px;">The score counts skills found in the '
                       'text. It does not judge layout, grammar or experience.</div>')


def tip_html(text):
    return f'<div class="tip">💡 {escape(text)}</div>'


def experience_html(rows, overall_text, level):
    """rows: list of (skill, experience_text). overall_text e.g. "6 years" or None."""
    if not rows and not overall_text:
        return card_html("Experience Found", '<div class="muted">No experience durations such as '
                         '"3 years" or "6 months" were found in this resume.</div>')
    body = '<div class="xhead"><span>Skill</span><span>Experience</span><span></span><span></span></div>'
    if overall_text:
        body += (f'<div class="xrow"><span class="skill">Overall experience</span>'
                 f'<span>{escape(overall_text)}</span><span></span><span></span></div>')
    for index, (skill, text) in enumerate(rows):
        body += (f'<div class="xrow" style="animation-delay:{index * 60}ms;"><span class="skill">{escape(skill)}</span>'
                 f'<span>{escape(text)}</span><span></span><span></span></div>')
    if level:
        body += f'<span class="level">Career level: {escape(level)}</span>'
    return card_html("Experience Found", body)


STATUS_TEXT = {"meets": "Meets", "short": "Not enough", "unknown": "Not stated", "missing": "Skill missing"}


def experience_check_html(rows):
    """rows: list of (skill, required_text, have_text, status)."""
    body = ('<div class="xhead"><span>Skill</span><span>Job needs</span><span>Resume shows</span>'
            '<span>Result</span></div>')
    for index, (skill, needed, have, status) in enumerate(rows):
        status = status if status in STATUS_TEXT else "unknown"
        body += (f'<div class="xrow" style="animation-delay:{index * 60}ms;"><span class="skill">{escape(skill)}</span>'
                 f'<span>{escape(needed)}</span><span>{escape(have)}</span>'
                 f'<span class="status {status}">{STATUS_TEXT[status]}</span></div>')
    return card_html("Experience Check", body)


def footer_html():
    return '<div class="footer-note">🔒 Your resume stays on this computer. Nothing is uploaded or stored.</div>'
