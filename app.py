"""New Eden Lodge - Porogaramu yo gucunga icumbi (Streamlit, Ikinyarwanda)."""
import base64
import hashlib
import hmac
import os
import re
import secrets as pysecrets
import time
from datetime import datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="New Eden Lodge",
    page_icon="🌿",
    layout="centered",
    initial_sidebar_state="collapsed",
)

COLUMNS = ["Itariki", "Izina", "Icyumba", "Ijoro", "Igiciro ku ijoro", "Igiciro cyose", "Uwabyanditse"]
ROOMS = {"Icyumba gisanzwe": 5000, "Icyumba cyiza": 7000, "Icyumba cy'umuryango": 10000}
LODGE_PHONE = "+250 788 499 611"
LOCAL_FILE = "data_demo.csv"
USERS_FILE = "users_demo.csv"
U_NAME, U_HASH, U_ON, U_DATE = "Izina ryo kwinjira", "Ijambo ry'ibanga (rihishwe)", "Rikora", "Ryaremwe"
USER_COLS = [U_NAME, U_HASH, U_ON, U_DATE]
USER_RE = re.compile(r"^[a-z0-9._-]{3,20}$")
ITEMS_T = ("Ibikoresho", ["Igikoresho", "Icyiciro", "Igipimo", "Ntarengwa"])
MOVES_T = ("Ingendo_Ububiko", ["Itariki", "Igikoresho", "Ubwoko", "Umubare", "Icyitonderwa", "Uwabyanditse"])
EXP_T = ("Amafaranga_Yasohotse", ["Itariki", "Icyiciro", "Ibisobanuro", "Amafaranga", "Uwabyanditse"])
STOCK_CATS = ["Isuku n'ubwiherero", "Amashuka n'ibyumba", "Ingufu n'amatara"]
EXP_CATS = ["Imishahara", "Ifunguro ry'abakozi", "Ibyaguzwe mu bubiko", "Ibitateganyijwe"]
STOCK_IN, STOCK_OUT = "Kwinjira", "Gusohoka"
STARTER_ITEMS = [
    ("Isabune", STOCK_CATS[0], "igice", 10),
    ("Impapuro z'isuku", STOCK_CATS[0], "umuzingo", 20),
    ("Ifu yo kumesa", STOCK_CATS[0], "kg", 2),
    ("Amatawo", STOCK_CATS[1], "igice", 5),
    ("Amashuka", STOCK_CATS[1], "igice", 5),
    ("Gaz", STOCK_CATS[2], "icupa", 1),
    ("Amakara", STOCK_CATS[2], "kg", 20),
    ("Amatara (ampule)", STOCK_CATS[2], "igice", 3),
]
DAYS = ["Kuwa mbere", "Kuwa kabiri", "Kuwa gatatu", "Kuwa kane", "Kuwa gatanu", "Kuwa gatandatu", "Ku cyumweru"]
MONTHS = ["Mutarama", "Gashyantare", "Werurwe", "Mata", "Gicurasi", "Kamena",
          "Nyakanga", "Kanama", "Nzeri", "Ukwakira", "Ugushyingo", "Ukuboza"]

# ---------- IMIPFUNGANYO Y'UMUTWE (header) - hindura hano ----------
HEADER_ICON = "🌿"                                         # emoji imbere y'izina; ushobora kuyisiba ukayireka ubusa ""
HEADER_TITLE = "New Eden Lodge"                            # umutwe munini
HEADER_TAGLINE = "Nyamagabe · Icumbi ryita ku bidukikije"  # umurongo muto munsi y'umutwe
# Ifoto: shyira dosiye "header.jpg" (cyangwa .png, .webp) muri folder "assets" iri iruhande rwa app.py

st.markdown(
    """<style>
#MainMenu, footer, [data-testid="stMainMenu"] {visibility: hidden;}
.block-container {padding-top: 1.1rem; padding-bottom: 3rem; max-width: 640px;}
input, textarea {font-size: 16px !important;}
.banner {background: linear-gradient(135deg, #1B5E20, #4C9A5B); color: #fff; padding: 18px 20px;
         border-radius: 18px; margin-bottom: 14px; box-shadow: 0 4px 14px rgba(27,94,32,.25);}
.banner h1 {margin: 0; font-size: 1.55rem; color: #fff; padding: 0;}
.banner.has-img {min-height: 180px; display: flex; flex-direction: column; justify-content: flex-end; background-size: cover; background-position: center;}
.banner.has-img h1, .banner.has-img p, .banner.has-img .hi {text-shadow: 0 1px 6px rgba(0,0,0,.55);}
.banner p {margin: 3px 0 0; opacity: .95; font-size: .95rem;}
.banner .hi {margin-top: 10px; font-size: 1.05rem; font-weight: 600;}
.stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin: 6px 0 14px;}
.stat {background: #fff; border: 1px solid #D5E5D0; border-left: 5px solid #2E7D32; border-radius: 12px; padding: 10px 14px;}
.stat-l {font-size: .8rem; color: #4A5D4A;}
.stat-v {font-size: 1.3rem; font-weight: 700; color: #1B5E20;}
.preview {background: #fff; border: 1px dashed #4C9A5B; border-radius: 14px; padding: 12px 16px; margin: 8px 0 12px;}
.preview b {color: #1B5E20; font-size: 1.15rem;}
.eco {background: #fff; border-left: 5px solid #2E7D32; border-radius: 10px; padding: 10px 14px; margin: 8px 0;}
.stButton > button, .stLinkButton > a, .stDownloadButton > button {border-radius: 12px; min-height: 50px; font-weight: 600;}
.st-key-tiles [data-testid="stHorizontalBlock"] {flex-direction: row !important; flex-wrap: nowrap !important; gap: 12px;}
.st-key-tiles [data-testid="stColumn"], .st-key-tiles [data-testid="column"] {min-width: 0 !important; flex: 1 1 0 !important; width: auto !important;}
.st-key-tiles button {min-height: 100px; border-radius: 18px; background: #fff; border: 1px solid #CFE2C8;
         box-shadow: 0 2px 6px rgba(0,0,0,.06); flex-direction: column; gap: 4px;}
.st-key-tiles button:hover {border-color: #2E7D32; background: #F1F8EE;}
.st-key-tiles button p {font-size: .98rem; font-weight: 600; text-align: center;}
</style>""",
    unsafe_allow_html=True,
)


# ---------- Ibikoresho rusange ----------
def today():
    return datetime.now(ZoneInfo("Africa/Kigali")).date()


def date_kin(d):
    return f"{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}"


def fmt(n):
    return f"{int(n):,}".replace(",", " ") + " FRW"


@st.cache_data
def header_image_uri():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    for ext, mime in (("jpg", "image/jpeg"), ("jpeg", "image/jpeg"), ("png", "image/png"), ("webp", "image/webp")):
        path = os.path.join(folder, f"header.{ext}")
        if os.path.exists(path):
            with open(path, "rb") as f:
                return f"data:{mime};base64," + base64.b64encode(f.read()).decode()
    return None


def banner(greeting=None):
    hi = f'<div class="hi">{greeting}</div>' if greeting else ""
    icon = f"{HEADER_ICON} " if HEADER_ICON else ""
    uri = header_image_uri()
    if uri:
        style = (
            ' style="background-image: linear-gradient(rgba(15,55,25,.35), rgba(15,55,25,.78)), '
            f"url('{uri}');\""
        )
        cls = "banner has-img"
    else:
        style, cls = "", "banner"
    st.markdown(
        f'<div class="{cls}"{style}><h1>{icon}{HEADER_TITLE}</h1><p>{HEADER_TAGLINE}</p>{hi}</div>',
        unsafe_allow_html=True,
    )


def stat_cards(items):
    cells = "".join(
        f'<div class="stat"><div class="stat-l">{label}</div><div class="stat-v">{value}</div></div>'
        for label, value in items
    )
    st.markdown(f'<div class="stats">{cells}</div>', unsafe_allow_html=True)


def secret(key, default=None):
    try:
        return st.secrets[key] if key in st.secrets else default
    except Exception:
        return default


# ---------- Ububiko (Google Sheets cyangwa dosiye yo kugerageza) ----------
USE_SHEETS = secret("gcp_service_account") is not None and secret("sheet_id") is not None
PEM_BEGIN, PEM_END = "-----BEGIN PRIVATE KEY-----", "-----END PRIVATE KEY-----"


def clean_key(key):
    """Repair a private key whose line breaks or spacing were damaged when pasted."""
    body = str(key).replace("\\n", "\n").replace(PEM_BEGIN, "").replace(PEM_END, "")
    body = "".join(body.split()).strip("\"'")
    lines = [body[i : i + 64] for i in range(0, len(body), 64)]
    return PEM_BEGIN + "\n" + "\n".join(lines) + "\n" + PEM_END + "\n"


def _creds():
    from google.oauth2.service_account import Credentials

    info = dict(st.secrets["gcp_service_account"])
    info["private_key"] = clean_key(info["private_key"])
    return Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )


@st.cache_resource
def get_ws(name, cols):
    import gspread

    sh = gspread.authorize(_creds()).open_by_key(st.secrets["sheet_id"])
    try:
        ws = sh.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(name, rows=2000, cols=len(cols))
    if not ws.row_values(1):
        ws.append_row(list(cols))
    return ws


def guests_ws():
    return get_ws("Abashyitsi", tuple(COLUMNS))


def load():
    if USE_SHEETS:
        df = pd.DataFrame(guests_ws().get_all_records(), columns=COLUMNS)
    elif os.path.exists(LOCAL_FILE):
        df = pd.read_csv(LOCAL_FILE)
    else:
        df = pd.DataFrame(columns=COLUMNS)
    if not df.empty:
        df["Itariki"] = pd.to_datetime(df["Itariki"], errors="coerce").dt.date
        for c in ["Ijoro", "Igiciro ku ijoro", "Igiciro cyose"]:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    return df


def add(row):
    if USE_SHEETS:
        guests_ws().append_row(row, value_input_option="RAW")
    else:
        pd.DataFrame([row], columns=COLUMNS).to_csv(
            LOCAL_FILE, mode="a", header=not os.path.exists(LOCAL_FILE), index=False
        )


def delete(pos):
    if USE_SHEETS:
        guests_ws().delete_rows(pos + 2)
    else:
        df = pd.read_csv(LOCAL_FILE)
        df.drop(index=pos).to_csv(LOCAL_FILE, index=False)


def t_file(t):
    return f"demo_{t[0]}.csv"


def t_load(t):
    name, cols = t
    if USE_SHEETS:
        df = pd.DataFrame(get_ws(name, tuple(cols)).get_all_records(), columns=cols)
    elif os.path.exists(t_file(t)):
        df = pd.read_csv(t_file(t))
    else:
        df = pd.DataFrame(columns=cols)
    if not df.empty:
        if "Itariki" in cols:
            df["Itariki"] = pd.to_datetime(df["Itariki"], errors="coerce").dt.date
        for c in ("Umubare", "Ntarengwa", "Amafaranga"):
            if c in cols:
                df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
        if "Amafaranga" in cols:
            df["Amafaranga"] = df["Amafaranga"].astype(int)
    return df


def t_add(t, row):
    name, cols = t
    if USE_SHEETS:
        get_ws(name, tuple(cols)).append_row(row, value_input_option="RAW")
    else:
        pd.DataFrame([row], columns=cols).to_csv(t_file(t), mode="a", header=not os.path.exists(t_file(t)), index=False)


def t_delete(t, pos):
    name, cols = t
    if USE_SHEETS:
        get_ws(name, tuple(cols)).delete_rows(pos + 2)
    else:
        pd.read_csv(t_file(t)).drop(index=pos).to_csv(t_file(t), index=False)


def qty(x):
    return f"{float(x):g}"


def stock_levels():
    items, mv = t_load(ITEMS_T), t_load(MOVES_T)
    if items.empty:
        return items.assign(Hasigaye=pd.Series(dtype=float), **{"Hafi gushira": pd.Series(dtype=bool)})
    if mv.empty:
        ins = outs = pd.Series(dtype=float)
    else:
        ins = mv[mv["Ubwoko"] == STOCK_IN].groupby("Igikoresho")["Umubare"].sum()
        outs = mv[mv["Ubwoko"] == STOCK_OUT].groupby("Igikoresho")["Umubare"].sum()
    items["Hasigaye"] = items["Igikoresho"].map(ins).fillna(0) - items["Igikoresho"].map(outs).fillna(0)
    items["Hafi gushira"] = items["Hasigaye"] <= items["Ntarengwa"]
    return items


def period_sums(frame, col, d):
    """Total of `col` for the day, the week (Monday-Sunday) and the month of date d."""
    if frame.empty:
        return 0, 0, 0
    wk_start = d - timedelta(days=d.weekday())
    wk_end = wk_start + timedelta(days=6)
    day = frame.loc[frame["Itariki"] == d, col].sum()
    week = frame.loc[(frame["Itariki"] >= wk_start) & (frame["Itariki"] <= wk_end), col].sum()
    month = frame.loc[frame["Itariki"].apply(lambda x: x.year == d.year and x.month == d.month), col].sum()
    return int(day), int(week), int(month)


def load_users():
    if USE_SHEETS:
        ws = get_ws("Abakozi", tuple(USER_COLS))
        df = pd.DataFrame(ws.get_all_records(numericise_ignore=["all"]), columns=USER_COLS)
    elif os.path.exists(USERS_FILE):
        df = pd.read_csv(USERS_FILE, dtype=str)
    else:
        df = pd.DataFrame(columns=USER_COLS)
    return df.fillna("").astype(str)


def save_users(df):
    if USE_SHEETS:
        ws = get_ws("Abakozi", tuple(USER_COLS))
        ws.clear()
        ws.update(range_name="A1", values=[USER_COLS] + df.values.tolist(), value_input_option="RAW")
    else:
        df.to_csv(USERS_FILE, index=False)


def eq(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


def hash_pw(pw, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${digest}"


def check_pw(pw, stored):
    try:
        salt, digest = stored.split("$")
        return eq(hash_pw(pw, salt).split("$")[1], digest)
    except ValueError:
        return False


# ---------- Kugenzura urufunguzo rwa Google ----------
if USE_SHEETS and not st.session_state.get("creds_ok"):
    try:
        _creds()
        st.session_state.creds_ok = True
    except Exception:
        raw = str(st.secrets["gcp_service_account"].get("private_key", ""))
        body = "".join(raw.replace("\\n", "\n").replace(PEM_BEGIN, "").replace(PEM_END, "").split())
        banner()
        st.error(
            "Urufunguzo rwa Google (private_key) muri Secrets ntirusomeka. "
            "Subiramo gukoporora dosiye yose ya secrets.toml muri Secrets, hanyuma Reboot app."
        )
        st.code(
            f"Diagnostics (no secret shown):\n"
            f"private_key length: {len(raw)}\n"
            f"starts with BEGIN line: {raw.strip().startswith(PEM_BEGIN)}\n"
            f"ends with END line: {raw.strip().endswith(PEM_END)}\n"
            f"key body characters: {len(body)} (a normal key has about 1600)\n"
            f"real line breaks: {raw.count(chr(10))}",
            language=None,
        )
        st.stop()

# ---------- Kwinjira (izina n'ijambo ry'ibanga) ----------
OWNER_USER, OWNER_PASS = secret("owner_username"), secret("owner_password")
DEMO = OWNER_USER is None or OWNER_PASS is None
if DEMO and USE_SHEETS:
    banner()
    st.error(
        "Nyiri icumbi ntarashyirwaho. Ongera 'owner_username' na 'owner_password' muri Secrets, "
        "hanyuma utangire porogaramu bundi bushya."
    )
    st.stop()
if DEMO:
    OWNER_USER, OWNER_PASS = "admin", "admin123"
OWNER_USER, OWNER_PASS = str(OWNER_USER), str(OWNER_PASS)


def authenticate(username, password):
    u = username.strip().lower()
    if eq(u, OWNER_USER.lower()) and eq(password, OWNER_PASS):
        return "owner", OWNER_USER.lower()
    df = load_users()
    row = df[df[U_NAME] == u]
    if not row.empty and row.iloc[0][U_ON] == "yego" and check_pw(password, row.iloc[0][U_HASH]):
        return "staff", u
    return None, None


if "role" not in st.session_state:
    banner("Murakaza neza")
    st.subheader("Injira")
    st.text_input("Izina ryo kwinjira", key="login_user", icon=":material/person:")
    st.text_input("Ijambo ry'ibanga", type="password", key="login_pw", icon=":material/lock:")
    locked = st.session_state.get("fails", 0) >= 5
    if locked:
        st.error("Mwagerageje inshuro nyinshi. Ongera ufungure urupapuro nyuma y'akanya.")
    if st.button("Injira", type="primary", width="stretch", disabled=locked, icon=":material/login:"):
        role, user = authenticate(st.session_state.login_user, st.session_state.login_pw)
        if role:
            st.session_state.role, st.session_state.user = role, user
            st.session_state.page = "home"
            st.rerun()
        else:
            st.session_state.fails = st.session_state.get("fails", 0) + 1
            time.sleep(1)
            st.error("Izina cyangwa ijambo ry'ibanga si byo. Ongera ugerageze.")
    if DEMO:
        st.info("Uburyo bwo kugerageza: izina ni admin, ijambo ry'ibanga ni admin123.")
    st.stop()

OWNER = st.session_state.role == "owner"
ROLE_NAME = st.session_state.user

# ---------- Kujya ku yindi paji ----------
ALLOWED = ["Andika", "Abashyitsi", "Ubutumwa", "Isuku"] + (
    ["Amafaranga", "Ububiko", "Ibyasohotse", "Abakozi", "Gukosora"] if OWNER else ["Konti"]
)
PAGE = st.session_state.get("page", "home")
if PAGE not in ALLOWED:
    PAGE = "home"


def go(page):
    st.session_state.page = page


def head(title):
    st.button("Subira ahabanza", icon=":material/arrow_back:", on_click=go, args=("home",), key=f"back_{PAGE}")
    st.subheader(title)


def show_flash(key):
    flash = st.session_state.pop(key, None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])


# ---------- Imyiteguro y'ifishi n'ibikorwa ----------
first_room = list(ROOMS)[0]
st.session_state.setdefault("room", first_room)
st.session_state.setdefault("unit", ROOMS[first_room])
st.session_state.setdefault("nights", 1)
st.session_state.setdefault("name", "")
st.session_state.setdefault("when", today())
st.session_state.setdefault("mv_type", STOCK_IN)
st.session_state.setdefault("mv_qty", 1.0)
st.session_state.setdefault("mv_cost", 0)
st.session_state.setdefault("mv_note", "")
st.session_state.setdefault("mv_date", today())
st.session_state.setdefault("ex_date", today())
st.session_state.setdefault("ex_amt", 0)
st.session_state.setdefault("ex_desc", "")
st.session_state.setdefault("it_unit", "igice")
st.session_state.setdefault("it_min", 0.0)
st.session_state.setdefault("it_name", "")
st.session_state.setdefault("stock_view", "Urutonde")
st.session_state.setdefault("exp_view", "Andika")
st.session_state.setdefault("rev_view", "Iminsi 7")


def on_room():
    st.session_state.unit = ROOMS[st.session_state.room]


def save_guest():
    name = st.session_state.name.strip()
    if not name:
        st.session_state.flash = ("err", "Andika izina ry'umushyitsi.")
        return
    nights, unit = int(st.session_state.nights), int(st.session_state.unit)
    total = nights * unit
    add([st.session_state.when.isoformat(), name, st.session_state.room, nights, unit, total, ROLE_NAME])
    st.session_state.flash = ("ok", f"Byanditswe: {name} · {fmt(total)}")
    st.session_state.name = ""
    st.session_state.nights = 1
    st.session_state.unit = ROOMS[st.session_state.room]
    st.session_state.when = today()


PW_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def gen_pw():
    st.session_state.new_pw = "".join(pysecrets.choice(PW_ALPHABET) for _ in range(8))


def create_staff():
    u, p = st.session_state.new_user.strip().lower(), st.session_state.new_pw
    users = load_users()
    if not USER_RE.match(u):
        st.session_state.flash_staff = ("err", "Izina ryo kwinjira rigomba kuba inyuguti nto n'imibare (3 kugeza kuri 20).")
    elif u == OWNER_USER.lower() or (users[U_NAME] == u).any():
        st.session_state.flash_staff = ("err", "Iryo zina rirakoreshwa. Hitamo irindi.")
    elif len(p) < 6:
        st.session_state.flash_staff = ("err", "Ijambo ry'ibanga rigomba kuba nibura inyuguti 6.")
    else:
        new = pd.DataFrame([[u, hash_pw(p), "yego", today().isoformat()]], columns=USER_COLS)
        save_users(pd.concat([users, new], ignore_index=True))
        st.session_state.flash_staff = ("ok", f"Konti yafunguwe. Izina: {u} · Ijambo ry'ibanga: {p} (ribwire umukozi).")
        st.session_state.new_user = ""
        st.session_state.new_pw = ""


def reset_pw():
    who, p = st.session_state.manage_user, st.session_state.reset_pw
    if len(p) < 6:
        st.session_state.flash_staff = ("err", "Ijambo ry'ibanga rigomba kuba nibura inyuguti 6.")
        return
    users = load_users()
    users.loc[users[U_NAME] == who, U_HASH] = hash_pw(p)
    save_users(users)
    st.session_state.flash_staff = ("ok", f"Ijambo ry'ibanga rishya rya {who}: {p} (ribwire umukozi).")
    st.session_state.reset_pw = ""


def toggle_user():
    who = st.session_state.manage_user
    users = load_users()
    mask = users[U_NAME] == who
    on = users.loc[mask, U_ON].iloc[0] == "yego"
    users.loc[mask, U_ON] = "oya" if on else "yego"
    save_users(users)
    st.session_state.flash_staff = ("ok", f"Konti ya {who} {'yahagaritswe' if on else 'yongeye gukora'}.")


def change_own_pw():
    me = st.session_state.user
    users = load_users()
    mask = users[U_NAME] == me
    if mask.any() and check_pw(st.session_state.cur_pw, users.loc[mask, U_HASH].iloc[0]):
        if len(st.session_state.my_pw) < 6:
            st.session_state.flash_me = ("err", "Ijambo ry'ibanga rishya rigomba kuba nibura inyuguti 6.")
        elif st.session_state.my_pw != st.session_state.my_pw2:
            st.session_state.flash_me = ("err", "Amagambo y'ibanga mashya ntahuye.")
        else:
            users.loc[mask, U_HASH] = hash_pw(st.session_state.my_pw)
            save_users(users)
            st.session_state.flash_me = ("ok", "Ijambo ry'ibanga ryahinduwe.")
            st.session_state.cur_pw = st.session_state.my_pw = st.session_state.my_pw2 = ""
    else:
        st.session_state.flash_me = ("err", "Ijambo ry'ibanga risanzweho si ryo.")


def add_item():
    name = st.session_state.it_name.strip()
    items = t_load(ITEMS_T)
    if not name:
        st.session_state.flash_stock = ("err", "Andika izina ry'igikoresho.")
    elif (items["Igikoresho"].astype(str).str.lower() == name.lower()).any():
        st.session_state.flash_stock = ("err", "Icyo gikoresho gisanzwe gihari.")
    else:
        unit = st.session_state.it_unit.strip() or "igice"
        t_add(ITEMS_T, [name, st.session_state.it_cat, unit, float(st.session_state.it_min)])
        st.session_state.flash_stock = ("ok", f"Igikoresho cyongeweho: {name}.")
        st.session_state.it_name = ""


def seed_items():
    items = t_load(ITEMS_T)
    have = set(items["Igikoresho"].astype(str).str.lower()) if not items.empty else set()
    n = 0
    for name, cat, unit, low in STARTER_ITEMS:
        if name.lower() not in have:
            t_add(ITEMS_T, [name, cat, unit, float(low)])
            n += 1
    st.session_state.flash_stock = ("ok", f"Hongeweho ibikoresho {n}. Ushobora kubisiba cyangwa kongeraho ibindi.")


def save_move():
    item, kind, amount = st.session_state.get("mv_item"), st.session_state.mv_type, float(st.session_state.mv_qty)
    if not item:
        st.session_state.flash_stock = ("err", "Hitamo igikoresho.")
        return
    if amount <= 0:
        st.session_state.flash_stock = ("err", "Umubare ugomba kurenza 0.")
        return
    levels = stock_levels()
    have = float(levels.loc[levels["Igikoresho"] == item, "Hasigaye"].iloc[0])
    if kind == STOCK_OUT and amount > have:
        st.session_state.flash_stock = ("err", f"Mu bubiko hasigaye {qty(have)} gusa.")
        return
    when = st.session_state.mv_date.isoformat()
    t_add(MOVES_T, [when, item, kind, amount, st.session_state.mv_note.strip(), ROLE_NAME])
    msg = f"Byanditswe: {item} · {kind} · {qty(amount)}"
    cost = int(st.session_state.mv_cost)
    if kind == STOCK_IN and cost > 0:
        t_add(EXP_T, [when, "Ibyaguzwe mu bubiko", f"{item} x{qty(amount)}", cost, ROLE_NAME])
        msg += f" · ayasohotse {fmt(cost)} yanditswe"
    st.session_state.flash_stock = ("ok", msg)
    st.session_state.mv_qty = 1.0
    st.session_state.mv_cost = 0
    st.session_state.mv_note = ""


def save_expense():
    amount = int(st.session_state.ex_amt)
    if amount <= 0:
        st.session_state.flash_exp = ("err", "Andika amafaranga arenze 0.")
        return
    cat = st.session_state.ex_cat
    desc = st.session_state.ex_desc.strip() or cat
    t_add(EXP_T, [st.session_state.ex_date.isoformat(), cat, desc, amount, ROLE_NAME])
    st.session_state.flash_exp = ("ok", f"Byanditswe: {cat} · {fmt(amount)}")
    st.session_state.ex_amt = 0
    st.session_state.ex_desc = ""


def logout():
    st.session_state.clear()


# ---------- Ibikubiyemo by'ubutumwa n'isuku ----------
WELCOME = (
    "Muraho neza {izina}! Tubahaye ikaze muri New Eden Lodge i Nyamagabe. "
    "Twishimiye kubakira mu icumbi ryacu ryita ku bidukikije. Mwumve nk'abari iwanyu. "
    "Nimukenera ikintu cyose, mutubwire kuri {tel}. Mugire igihe cyiza!"
)
GOODBYE = (
    "Murakoze cyane {izina} kudusura muri New Eden Lodge! Twishimiye kubakira. "
    "Mugire urugendo rwiza. Niba mwakunze uko mwakiriwe, mudusigire igitekerezo kuri Google, "
    "maze muzagaruke vuba. Murakoze!"
)
ROOM_TASKS = [
    "Gufungura amadirishya no guhumeka icyumba",
    "Gufura uburiri no gusasa neza",
    "Gukubura no guhanagura hasi",
    "Kwoza ubwiherero n'ubwogero",
    "Kuzuza isabune n'impapuro z'isuku",
    "Gukusanya imyanda no kuyitandukanya (ibora / itabora)",
]
OUT_TASKS = [
    "Gukubura mu mbuga no ku irembo",
    "Gukusanya imyanda yo hanze",
    "Kuhira indabo n'ibiti (mu gitondo kare cyangwa nimugoroba)",
    "Gusukura aho abashyitsi bicara no kwakirira",
]
WEEK = {
    "Kuwa mbere": "Guhindura amashuka n'amatawo mu byumba byose",
    "Kuwa kabiri": "Kwoza amadirishya, inzugi n'ibirahuri",
    "Kuwa gatatu": "Gutunganya ubusitani, gutema ibyatsi no gutera ifumbire y'imborera",
    "Kuwa kane": "Kwoza igikoni, aho barira n'ibikoresho",
    "Kuwa gatanu": "Gusuzuma amazi n'amashanyarazi: gukosora ibitemba n'ibimeneka",
    "Kuwa gatandatu": "Gukubura cyane aho abashyitsi bakirirwa no mu bikoni",
    "Ku cyumweru": "Gusuzuma ibikoresho byose no gutegura icyumweru gitaha",
}
MONTH_TASKS = [
    "Gukaraba ibitanda, ibiringiti n'imyenda y'amadirishya",
    "Kwoza imiyoboro y'amazi n'imihanda y'amazi y'imvura",
    "Gusuzuma udukoko no gukumira isazi n'imibu",
    "Kuvugurura ibimera n'indabo",
]

# =====================================================================
# AHABANZA (home)
# =====================================================================
if PAGE == "home":
    banner(f"Muraho, {ROLE_NAME}")
    st.caption(date_kin(today()))
    if DEMO or not USE_SHEETS:
        st.warning("Uburyo bwo kugerageza: amakuru ntabikwa burundu. Reba README kugira ngo uhuze na Google Sheets.")
    df = load()
    t = today()
    if df.empty:
        n_today, rev_today, rev_month = 0, 0, 0
    else:
        n_today = int((df["Itariki"] == t).sum())
        rev_today = df.loc[df["Itariki"] == t, "Igiciro cyose"].sum()
        rev_month = df.loc[df["Itariki"].apply(lambda x: x.year == t.year and x.month == t.month), "Igiciro cyose"].sum()
    if OWNER:
        exp_month = period_sums(t_load(EXP_T), "Amafaranga", t)[2]
        stat_cards([
            ("Uyu munsi", fmt(rev_today)),
            ("Abashyitsi uyu munsi", str(n_today)),
            ("Uku kwezi", fmt(rev_month)),
            ("Inyungu uku kwezi", fmt(rev_month - exp_month)),
        ])
        levels = stock_levels()
        low = levels[levels["Hafi gushira"]] if not levels.empty else levels
        if not low.empty:
            names = ", ".join(f"{r.Igikoresho} ({qty(r.Hasigaye)} {r.Igipimo})" for r in low.head(5).itertuples())
            st.warning(f"Bigiye gushira mu bubiko: {names}")
            st.button("Reba ububiko", icon=":material/inventory_2:", on_click=go, args=("Ububiko",), key="low_stock_btn")
    else:
        stat_cards([("Abanditswe uyu munsi", str(n_today))])

    tiles = [
        ("Andika umushyitsi", "Andika", "add_circle"),
        ("Abashyitsi", "Abashyitsi", "groups"),
        ("Ubutumwa", "Ubutumwa", "chat"),
        ("Isuku", "Isuku", "cleaning_services"),
    ]
    if OWNER:
        tiles = [
            ("Andika umushyitsi", "Andika", "add_circle"),
            ("Amafaranga", "Amafaranga", "payments"),
            ("Abashyitsi", "Abashyitsi", "groups"),
            ("Ububiko", "Ububiko", "inventory_2"),
            ("Ibyasohotse", "Ibyasohotse", "receipt_long"),
            ("Ubutumwa", "Ubutumwa", "chat"),
            ("Isuku", "Isuku", "cleaning_services"),
            ("Abakozi", "Abakozi", "manage_accounts"),
            ("Gukosora", "Gukosora", "delete"),
        ]
    else:
        tiles.append(("Konti yanjye", "Konti", "key"))
    with st.container(key="tiles"):
        for i in range(0, len(tiles), 2):
            cols = st.columns(2)
            for col, (label, page, icon) in zip(cols, tiles[i : i + 2]):
                col.button(label, icon=f":material/{icon}:", key=f"tile_{page}", on_click=go, args=(page,), width="stretch")
    st.divider()
    st.button("Sohoka", icon=":material/logout:", on_click=logout, width="stretch")

# =====================================================================
# ANDIKA UMUSHYITSI
# =====================================================================
elif PAGE == "Andika":
    head("Andika umushyitsi mushya")
    show_flash("flash")
    st.text_input("Izina ry'umushyitsi", key="name", placeholder="Urugero: Jean Mukamana", icon=":material/person:")
    st.radio(
        "Icyumba",
        list(ROOMS),
        key="room",
        on_change=on_room,
        format_func=lambda r: f"{r} · {fmt(ROOMS[r])}",
    )
    st.number_input("Ijoro ryaraye (umubare)", min_value=1, max_value=60, step=1, key="nights")
    with st.expander("Hindura igiciro cyangwa itariki (si ngombwa)"):
        st.number_input("Igiciro ku ijoro (FRW)", min_value=0, step=500, key="unit")
        st.date_input("Itariki", key="when")
    total = st.session_state.nights * st.session_state.unit
    who = st.session_state.name.strip() or "—"
    st.markdown(
        f'<div class="preview">{who} · {st.session_state.room} · {st.session_state.nights} ijoro<br>'
        f"Igiciro cyose: <b>{fmt(total)}</b></div>",
        unsafe_allow_html=True,
    )
    st.button("Bika", type="primary", width="stretch", on_click=save_guest, icon=":material/check_circle:")

# =====================================================================
# AMAFARANGA (nyiri icumbi gusa)
# =====================================================================
elif PAGE == "Amafaranga":
    head("Amafaranga yinjiye n'ayasohotse")
    df = load()
    ex = t_load(EXP_T)
    d = st.date_input("Hitamo itariki", value=today(), key="rev_date")
    rev, exp = period_sums(df, "Igiciro cyose", d), period_sums(ex, "Amafaranga", d)
    names3 = ["Uwo munsi", "Icyumweru", "Ukwezi"]
    st.markdown("**Amafaranga yinjiye**")
    stat_cards(list(zip(names3, map(fmt, rev))))
    st.markdown("**Amafaranga yasohotse**")
    stat_cards(list(zip(names3, map(fmt, exp))))
    st.markdown("**Inyungu (yinjiye - yasohotse)**")
    stat_cards(list(zip(names3, (fmt(r - e) for r, e in zip(rev, exp)))))
    if df.empty:
        st.info("Nta mashyitsi aratangira kwandikwa.")
    else:
        in_day = df["Itariki"] == d
        in_month = df["Itariki"].apply(lambda x: x.year == d.year and x.month == d.month)
        view = st.segmented_control("Reba", ["Iminsi 7", "Ukwezi kose", "Ibyumba"], key="rev_view") or "Iminsi 7"
        if view == "Ibyumba":
            sub = df.loc[in_month]
            if sub.empty:
                st.info("Nta mashyitsi muri uku kwezi.")
            else:
                by_room = sub.groupby("Icyumba").agg(Abashyitsi=("Izina", "count"), Amafaranga=("Igiciro cyose", "sum")).reset_index()
                by_room["Amafaranga"] = by_room["Amafaranga"].apply(fmt)
                st.dataframe(by_room, hide_index=True, width="stretch")
        else:
            start = d - timedelta(days=6) if view == "Iminsi 7" else d.replace(day=1)
            end = d if view == "Iminsi 7" else (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            idx = pd.date_range(start, end).date
            series = df.groupby("Itariki")["Igiciro cyose"].sum().reindex(idx, fill_value=0)
            st.bar_chart(series, color="#2E7D32")
        day_rows = df.loc[in_day]
        if not day_rows.empty:
            st.markdown(f"**Abashyitsi ba {date_kin(d)}**")
            st.dataframe(day_rows[["Izina", "Icyumba", "Ijoro", "Igiciro cyose", "Uwabyanditse"]], hide_index=True, width="stretch")
        st.download_button(
            "Kuramo amakuru yose (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            file_name="new-eden-lodge.csv",
            mime="text/csv",
            width="stretch",
            icon=":material/download:",
        )

# =====================================================================
# ABASHYITSI
# =====================================================================
elif PAGE == "Abashyitsi":
    head("Abashyitsi")
    df = load()
    if df.empty:
        st.info("Nta mashyitsi aratangira kwandikwa.")
    else:
        q = st.text_input("Shakisha izina", placeholder="Andika izina...", icon=":material/search:")
        rows = df if not q.strip() else df[df["Izina"].str.contains(q.strip(), case=False, na=False)]
        rows = rows.sort_values("Itariki", ascending=False, kind="stable").head(50)
        if rows.empty:
            st.info("Nta mushyitsi wabonetse.")
        else:
            show = rows[["Itariki", "Izina", "Icyumba", "Ijoro", "Igiciro cyose"]].copy()
            show["Igiciro cyose"] = show["Igiciro cyose"].apply(fmt)
            st.dataframe(show, hide_index=True, width="stretch")
            st.caption(f"Hagaragajwe {len(rows)} baheruka.")

# =====================================================================
# UBUTUMWA
# =====================================================================
elif PAGE == "Ubutumwa":
    head("Ubutumwa bwo kwakira no gusezera")
    gname = st.text_input("Izina ry'umushyitsi", key="msg_name", icon=":material/person:")
    gphone = st.text_input("Telefoni ya WhatsApp (si ngombwa)", key="msg_phone", placeholder="0788xxxxxx", icon=":material/call:")
    digits = re.sub(r"\D", "", gphone)
    if digits.startswith("0") and len(digits) == 10:
        digits = "250" + digits[1:]
    who = gname.strip() or "mushyitsi wacu"
    for title, tpl in [("Ubutumwa bwo kwakira", WELCOME), ("Ubutumwa bwo gusezera", GOODBYE)]:
        text = tpl.format(izina=who, tel=LODGE_PHONE)
        st.markdown(f"**{title}**")
        st.code(text, language=None, wrap_lines=True)
        st.link_button("Ohereza kuri WhatsApp", f"https://wa.me/{digits}?text={quote(text)}", width="stretch", icon=":material/send:")

# =====================================================================
# ISUKU
# =====================================================================
elif PAGE == "Isuku":
    head("Gahunda y'isuku")
    t = today()
    st.markdown(f'<div class="eco"><b>Uyu munsi: {DAYS[t.weekday()]}</b><br>{WEEK[DAYS[t.weekday()]]}</div>', unsafe_allow_html=True)
    with st.expander("Buri munsi: mu byumba", expanded=True):
        st.markdown("\n".join(f"- {x}" for x in ROOM_TASKS))
    with st.expander("Buri munsi: hanze n'aho ducumbitse"):
        st.markdown("\n".join(f"- {x}" for x in OUT_TASKS))
    with st.expander("Buri cyumweru"):
        st.table(pd.DataFrame({"Umunsi": list(WEEK), "Igikorwa": list(WEEK.values())}))
    with st.expander("Buri kwezi"):
        st.markdown("\n".join(f"- {x}" for x in MONTH_TASKS))
    st.markdown(
        '<div class="eco"><b>Inama z\'icumbi ryita ku bidukikije</b><br>'
        "Koresha amazi make · Zimya amatara iyo ntawe uyakeneye · Koresha isabune n'imiti by'isuku bidahumanya · "
        "Tandukanya imyanda ibora n'itabora · Bwira abashyitsi gukoresha amatawo inshuro nyinshi.</div>",
        unsafe_allow_html=True,
    )

# =====================================================================
# ABAKOZI (nyiri icumbi gusa)
# =====================================================================
elif PAGE == "Abakozi":
    head("Konti z'abakozi")
    show_flash("flash_staff")
    st.markdown("**Fungura konti nshya**")
    st.text_input("Izina ryo kwinjira (inyuguti nto n'imibare)", key="new_user", icon=":material/person_add:")
    st.text_input("Ijambo ry'ibanga (nibura inyuguti 6)", key="new_pw", icon=":material/key:")
    c1, c2 = st.columns(2)
    c1.button("Tegura ijambo ry'ibanga", on_click=gen_pw, width="stretch")
    c2.button("Fungura konti", type="primary", on_click=create_staff, width="stretch")
    users = load_users()
    if not users.empty:
        st.divider()
        st.markdown("**Abakozi bariho**")
        st.dataframe(users[[U_NAME, U_ON, U_DATE]], hide_index=True, width="stretch")
        who = st.selectbox("Hitamo umukozi", users[U_NAME].tolist(), key="manage_user")
        st.text_input("Ijambo ry'ibanga rishya", key="reset_pw")
        st.button("Hindura ijambo ry'ibanga", on_click=reset_pw, width="stretch")
        is_on = users.loc[users[U_NAME] == who, U_ON].iloc[0] == "yego"
        st.button("Hagarika konti" if is_on else "Subiza konti", on_click=toggle_user, width="stretch")

# =====================================================================
# KONTI YANJYE (abakozi)
# =====================================================================
elif PAGE == "Konti":
    head("Konti yanjye")
    st.write(f"Winjiye nka: **{st.session_state.user}**")
    show_flash("flash_me")
    st.text_input("Ijambo ry'ibanga risanzweho", type="password", key="cur_pw")
    st.text_input("Ijambo ry'ibanga rishya", type="password", key="my_pw")
    st.text_input("Subiramo ijambo ry'ibanga rishya", type="password", key="my_pw2")
    st.button("Hindura ijambo ry'ibanga", type="primary", on_click=change_own_pw, width="stretch")

# =====================================================================
# GUKOSORA (nyiri icumbi gusa)
# =====================================================================
elif PAGE == "Ububiko":
    head("Ububiko")
    show_flash("flash_stock")
    levels = stock_levels()
    section = st.segmented_control("Igikorwa", ["Urutonde", "Ibinjiye/Ibisohotse", "Igikoresho gishya"], key="stock_view") or "Urutonde"
    if section == "Urutonde":
        if levels.empty:
            st.info("Nta bikoresho biri mu bubiko. Ongeraho igikoresho, cyangwa ukoreshe urutonde rw'ibanze.")
            st.button("Shyiraho urutonde rw'ibanze", on_click=seed_items, width="stretch", icon=":material/playlist_add:")
        else:
            low = levels[levels["Hafi gushira"]]
            if not low.empty:
                st.warning("Bigiye gushira: " + ", ".join(f"{r.Igikoresho} ({qty(r.Hasigaye)} {r.Igipimo})" for r in low.itertuples()))
            view = levels.copy()
            view["Hasigaye"] = view.apply(lambda r: f"{qty(r['Hasigaye'])} {r['Igipimo']}", axis=1)
            view["Ntarengwa"] = view["Ntarengwa"].map(qty)
            view["Imiterere"] = view["Hafi gushira"].map({True: "Hafi gushira", False: "Ni byiza"})
            st.dataframe(view[["Igikoresho", "Icyiciro", "Hasigaye", "Ntarengwa", "Imiterere"]], hide_index=True, width="stretch")
            mv = t_load(MOVES_T)
            if not mv.empty:
                st.markdown("**Ibyakozwe vuba**")
                st.dataframe(mv.tail(10).iloc[::-1][["Itariki", "Igikoresho", "Ubwoko", "Umubare", "Icyitonderwa"]], hide_index=True, width="stretch")
            with st.expander("Gusiba igikoresho"):
                pick = st.selectbox("Hitamo igikoresho", levels["Igikoresho"].tolist(), key="del_item")
                ok = st.checkbox("Nemeza ko nshaka kugisiba", key="del_item_ok")
                if st.button("Siba igikoresho", disabled=not ok, width="stretch", icon=":material/delete:"):
                    t_delete(ITEMS_T, levels.index[levels["Igikoresho"] == pick][0])
                    st.session_state.flash_stock = ("ok", f"{pick} cyasibwe.")
                    st.rerun()
    elif section == "Ibinjiye/Ibisohotse":
        if levels.empty:
            st.info("Banza wongere ibikoresho mu \"Urutonde\" cyangwa \"Igikoresho gishya\".")
        else:
            st.selectbox(
                "Igikoresho",
                levels["Igikoresho"].tolist(),
                key="mv_item",
                format_func=lambda n: f"{n} · hasigaye {qty(levels.loc[levels['Igikoresho'] == n, 'Hasigaye'].iloc[0])} {levels.loc[levels['Igikoresho'] == n, 'Igipimo'].iloc[0]}",
            )
            st.radio("Ni iki cyabaye?", [STOCK_IN, STOCK_OUT], key="mv_type", horizontal=True)
            st.number_input("Umubare", min_value=0.0, step=1.0, format="%g", key="mv_qty")
            if st.session_state.mv_type == STOCK_IN:
                st.number_input("Amafaranga yishyuwe (FRW, si ngombwa)", min_value=0, step=500, key="mv_cost",
                                help="Niba wujuje, azahita yandikwa mu mafaranga yasohotse.")
            st.text_input("Icyitonderwa (si ngombwa)", key="mv_note")
            st.date_input("Itariki", key="mv_date")
            st.button("Bika", type="primary", width="stretch", on_click=save_move, icon=":material/check_circle:")
    else:
        st.text_input("Izina ry'igikoresho", key="it_name", placeholder="Urugero: Isabune")
        st.selectbox("Icyiciro", STOCK_CATS, key="it_cat")
        c1, c2 = st.columns(2)
        c1.text_input("Igipimo", key="it_unit", help="Urugero: igice, kg, icupa, umuzingo")
        c2.number_input("Gihe cyo kuburira (ntarengwa)", min_value=0.0, step=1.0, format="%g", key="it_min",
                        help="Iyo hasigaye uyu mubare cyangwa munsi yawo, porogaramu iraburira.")
        st.button("Ongeraho igikoresho", type="primary", width="stretch", on_click=add_item, icon=":material/add:")

elif PAGE == "Ibyasohotse":
    head("Amafaranga yasohotse")
    show_flash("flash_exp")
    ex = t_load(EXP_T)
    section = st.segmented_control("Igikorwa", ["Andika", "Raporo"], key="exp_view") or "Andika"
    if section == "Andika":
        st.selectbox("Icyiciro", EXP_CATS, key="ex_cat")
        st.text_input("Ibisobanuro (si ngombwa)", key="ex_desc", placeholder="Urugero: umushahara wa Mutoni")
        st.number_input("Amafaranga (FRW)", min_value=0, step=500, key="ex_amt")
        st.date_input("Itariki", key="ex_date")
        st.button("Bika", type="primary", width="stretch", on_click=save_expense, icon=":material/check_circle:")
        if not ex.empty:
            st.markdown("**Ayaheruka kwandikwa**")
            recent = ex.tail(15).iloc[::-1][["Itariki", "Icyiciro", "Ibisobanuro", "Amafaranga"]].copy()
            recent["Amafaranga"] = recent["Amafaranga"].apply(fmt)
            st.dataframe(recent, hide_index=True, width="stretch")
            with st.expander("Gusiba inyandiko yanditse nabi"):
                last = ex.tail(30).iloc[::-1]
                options = {f"{r['Itariki']} · {r['Icyiciro']} · {fmt(r['Amafaranga'])}": i for i, r in last.iterrows()}
                pick = st.selectbox("Hitamo inyandiko", list(options), key="del_exp")
                ok = st.checkbox("Nemeza ko nshaka kuyisiba", key="del_exp_ok")
                if st.button("Siba", disabled=not ok, width="stretch", icon=":material/delete:", key="del_exp_btn"):
                    t_delete(EXP_T, options[pick])
                    st.session_state.flash_exp = ("ok", "Inyandiko yasibwe.")
                    st.rerun()
    else:
        d = st.date_input("Hitamo itariki", value=today(), key="exp_date_rep")
        day, week, month = period_sums(ex, "Amafaranga", d)
        stat_cards([("Uwo munsi", fmt(day)), ("Icyumweru", fmt(week)), ("Ukwezi", fmt(month))])
        if ex.empty:
            st.info("Nta mafaranga yasohotse aratangira kwandikwa.")
        else:
            in_month = ex["Itariki"].apply(lambda x: x.year == d.year and x.month == d.month)
            sub = ex.loc[in_month]
            if sub.empty:
                st.info("Nta mafaranga yasohotse muri uku kwezi.")
            else:
                st.markdown("**Ukwezi: ukurikije icyiciro**")
                by_cat = sub.groupby("Icyiciro")["Amafaranga"].sum().sort_values(ascending=False)
                st.bar_chart(by_cat, color="#C77D2E")
                table = by_cat.reset_index()
                table["Ijanisha"] = (table["Amafaranga"] / table["Amafaranga"].sum() * 100).round().astype(int).astype(str) + "%"
                table["Amafaranga"] = table["Amafaranga"].apply(fmt)
                st.dataframe(table, hide_index=True, width="stretch")
            st.download_button("Kuramo amakuru yose (CSV)", ex.to_csv(index=False).encode("utf-8"),
                               file_name="new-eden-lodge-expenses.csv", mime="text/csv", width="stretch", icon=":material/download:")

elif PAGE == "Gukosora":
    head("Gusiba inyandiko yanditse nabi")
    show_flash("flash")
    df = load()
    if df.empty:
        st.info("Nta nyandiko zihari.")
    else:
        last = df.tail(30).iloc[::-1]
        options = {f"{r['Itariki']} · {r['Izina']} · {fmt(r['Igiciro cyose'])}": i for i, r in last.iterrows()}
        pick = st.selectbox("Hitamo inyandiko", list(options))
        ok = st.checkbox("Nemeza ko nshaka kuyisiba")
        if st.button("Siba", disabled=not ok, width="stretch", icon=":material/delete:"):
            delete(options[pick])
            st.session_state.flash = ("ok", "Inyandiko yasibwe.")
            st.rerun()
