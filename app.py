"""New Eden Lodge - Porogaramu yo gucunga icumbi (Streamlit, Ikinyarwanda)."""
import hashlib
import hmac
import os
import re
import secrets as pysecrets
import time
from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(page_title="New Eden Lodge", page_icon="🌿", layout="centered")

COLUMNS = ["Itariki", "Izina", "Icyumba", "Ijoro", "Igiciro ku ijoro", "Igiciro cyose", "Uwabyanditse"]
ROOMS = {"Icyumba gisanzwe": 5000, "Icyumba cyiza": 7000, "Icyumba cy'umuryango": 10000}
LODGE_PHONE = "+250 788 499 611"
LOCAL_FILE = "data_demo.csv"
USERS_FILE = "users_demo.csv"
U_NAME, U_HASH, U_ON, U_DATE = "Izina ryo kwinjira", "Ijambo ry'ibanga (rihishwe)", "Rikora", "Ryaremwe"
USER_COLS = [U_NAME, U_HASH, U_ON, U_DATE]
USER_RE = re.compile(r"^[a-z0-9._-]{3,20}$")
DAYS = ["Kuwa mbere", "Kuwa kabiri", "Kuwa gatatu", "Kuwa kane", "Kuwa gatanu", "Kuwa gatandatu", "Ku cyumweru"]

st.markdown(
    """<style>
.banner{background:linear-gradient(135deg,#1F5E2B,#4C9A5B);color:#fff;padding:18px 20px;border-radius:14px;margin-bottom:14px}
.banner h1{margin:0;font-size:1.6rem;color:#fff;padding:0}
.banner p{margin:2px 0 0;opacity:.95}
.stButton>button,.stLinkButton>a{border-radius:10px;min-height:48px;font-weight:600}
div[data-testid="stMetric"]{background:#fff;border:1px solid #D5E5D0;border-radius:12px;padding:10px 14px}
.eco{background:#fff;border-left:5px solid #2E7D32;border-radius:8px;padding:10px 14px;margin:8px 0}
</style>""",
    unsafe_allow_html=True,
)


def banner():
    st.markdown(
        '<div class="banner"><h1>🌿 New Eden Lodge</h1><p>Nyamagabe · Icumbi ryita ku bidukikije</p></div>',
        unsafe_allow_html=True,
    )


def secret(key, default=None):
    try:
        return st.secrets[key] if key in st.secrets else default
    except Exception:
        return default


def fmt(n):
    return f"{int(n):,}".replace(",", " ") + " FRW"


def today():
    return datetime.now(ZoneInfo("Africa/Kigali")).date()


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
    banner()
    st.subheader("Injira")
    st.text_input("Izina ryo kwinjira", key="login_user")
    st.text_input("Ijambo ry'ibanga", type="password", key="login_pw")
    locked = st.session_state.get("fails", 0) >= 5
    if locked:
        st.error("Mwagerageje inshuro nyinshi. Ongera ufungure urupapuro nyuma y'akanya.")
    if st.button("Injira", type="primary", width="stretch", disabled=locked):
        role, user = authenticate(st.session_state.login_user, st.session_state.login_pw)
        if role:
            st.session_state.role, st.session_state.user = role, user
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

banner()
if DEMO or not USE_SHEETS:
    st.warning("Uburyo bwo kugerageza: amakuru ntabikwa burundu. Reba README kugira ngo uhuze na Google Sheets.")

# ---------- Imyiteguro y'ifishi ----------
first_room = list(ROOMS)[0]
st.session_state.setdefault("room", first_room)
st.session_state.setdefault("unit", ROOMS[first_room])
st.session_state.setdefault("nights", 1)
st.session_state.setdefault("name", "")
st.session_state.setdefault("when", today())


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


labels = ["Andika", "Abashyitsi", "Ubutumwa", "Isuku", "Konti"]
if OWNER:
    labels = ["Andika", "Amafaranga", "Abashyitsi", "Ubutumwa", "Isuku", "Abakozi", "Gukosora"]
tabs = dict(zip(labels, st.tabs(labels)))

# ---------- Andika umushyitsi ----------
with tabs["Andika"]:
    flash = st.session_state.pop("flash", None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])
    st.subheader("Andika umushyitsi mushya")
    st.text_input("Izina ry'umushyitsi", key="name")
    st.selectbox("Icyumba", list(ROOMS), key="room", on_change=on_room)
    c1, c2 = st.columns(2)
    c1.number_input("Ijoro ryaraye (umubare)", min_value=1, max_value=60, step=1, key="nights")
    c2.number_input("Igiciro ku ijoro (FRW)", min_value=0, step=500, key="unit")
    st.date_input("Itariki", key="when")
    st.metric("Igiciro cyose", fmt(st.session_state.nights * st.session_state.unit))
    st.button("Bika", type="primary", width="stretch", on_click=save_guest)

df = load()

# ---------- Amafaranga (nyiri icumbi gusa) ----------
if OWNER:
    with tabs["Amafaranga"]:
        st.subheader("Amafaranga yinjiye")
        d = st.date_input("Hitamo itariki", value=today(), key="rev_date")
        if df.empty:
            st.info("Nta mashyitsi aratangira kwandikwa.")
        else:
            wk_start = d - timedelta(days=d.weekday())
            wk_end = wk_start + timedelta(days=6)
            day_sum = df.loc[df["Itariki"] == d, "Igiciro cyose"].sum()
            wk_sum = df.loc[(df["Itariki"] >= wk_start) & (df["Itariki"] <= wk_end), "Igiciro cyose"].sum()
            mo_sum = df.loc[
                df["Itariki"].apply(lambda x: x.year == d.year and x.month == d.month), "Igiciro cyose"
            ].sum()
            st.metric("Uwo munsi", fmt(day_sum))
            st.metric("Icyumweru (kuva kuwa mbere)", fmt(wk_sum))
            st.metric("Ukwezi", fmt(mo_sum))
            view = st.radio("Reba", ["Iminsi 7", "Ukwezi kose"], horizontal=True)
            start = d - timedelta(days=6) if view == "Iminsi 7" else d.replace(day=1)
            end = d if view == "Iminsi 7" else (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            idx = pd.date_range(start, end).date
            series = df.groupby("Itariki")["Igiciro cyose"].sum().reindex(idx, fill_value=0)
            st.bar_chart(series, color="#2E7D32")
            st.download_button(
                "Kuramo amakuru yose (CSV)",
                df.to_csv(index=False).encode("utf-8"),
                file_name="new-eden-lodge.csv",
                mime="text/csv",
                width="stretch",
            )

# ---------- Abashyitsi ----------
with tabs["Abashyitsi"]:
    st.subheader("Abashyitsi baheruka kwandikwa")
    if df.empty:
        st.info("Nta mashyitsi aratangira kwandikwa.")
    else:
        recent = df.sort_values("Itariki", ascending=False, kind="stable").head(15)
        st.dataframe(
            recent[["Itariki", "Izina", "Icyumba", "Ijoro", "Igiciro cyose"]],
            width="stretch",
            hide_index=True,
        )

# ---------- Ubutumwa ----------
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
with tabs["Ubutumwa"]:
    st.subheader("Ubutumwa bwo kwakira no gusezera")
    gname = st.text_input("Izina ry'umushyitsi", key="msg_name")
    gphone = st.text_input("Telefoni ya WhatsApp (si ngombwa)", key="msg_phone", placeholder="0788xxxxxx")
    digits = re.sub(r"\D", "", gphone)
    if digits.startswith("0") and len(digits) == 10:
        digits = "250" + digits[1:]
    who = gname.strip() or "mushyitsi wacu"
    for title, tpl in [("Ubutumwa bwo kwakira", WELCOME), ("Ubutumwa bwo gusezera", GOODBYE)]:
        text = tpl.format(izina=who, tel=LODGE_PHONE)
        st.markdown(f"**{title}**")
        st.code(text, language=None, wrap_lines=True)
        st.link_button(
            "Ohereza kuri WhatsApp", f"https://wa.me/{digits}?text={quote(text)}", width="stretch"
        )

# ---------- Isuku ----------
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
with tabs["Isuku"]:
    st.subheader("Gahunda y'isuku")
    t = today()
    st.markdown(f'<div class="eco"><b>Uyu munsi: {DAYS[t.weekday()]}</b><br>{WEEK[DAYS[t.weekday()]]}</div>', unsafe_allow_html=True)
    st.markdown("**Buri munsi: mu byumba**")
    st.markdown("\n".join(f"- {x}" for x in ROOM_TASKS))
    st.markdown("**Buri munsi: hanze n'aho ducumbitse**")
    st.markdown("\n".join(f"- {x}" for x in OUT_TASKS))
    st.markdown("**Buri cyumweru**")
    st.table(pd.DataFrame({"Umunsi": list(WEEK), "Igikorwa": list(WEEK.values())}))
    st.markdown("**Buri kwezi**")
    st.markdown("\n".join(f"- {x}" for x in MONTH_TASKS))
    st.markdown(
        '<div class="eco"><b>Inama z\'icumbi ryita ku bidukikije</b><br>'
        "Koresha amazi make · Zimya amatara iyo ntawe uyakeneye · Koresha isabune n'imiti by'isuku bidahumanya · "
        "Tandukanya imyanda ibora n'itabora · Bwira abashyitsi gukoresha amatawo inshuro nyinshi.</div>",
        unsafe_allow_html=True,
    )

# ---------- Abakozi (nyiri icumbi gusa) ----------
if OWNER:
    with tabs["Abakozi"]:
        st.subheader("Konti z'abakozi")
        flash = st.session_state.pop("flash_staff", None)
        if flash:
            (st.success if flash[0] == "ok" else st.error)(flash[1])
        st.markdown("**Fungura konti nshya**")
        st.text_input("Izina ryo kwinjira (inyuguti nto n'imibare)", key="new_user")
        st.text_input("Ijambo ry'ibanga (nibura inyuguti 6)", key="new_pw")
        c1, c2 = st.columns(2)
        c1.button("Tegura ijambo ry'ibanga", on_click=gen_pw, width="stretch")
        c2.button("Fungura konti", type="primary", on_click=create_staff, width="stretch")
        users = load_users()
        if not users.empty:
            st.markdown("**Abakozi bariho**")
            st.dataframe(users[[U_NAME, U_ON, U_DATE]], hide_index=True, width="stretch")
            who = st.selectbox("Hitamo umukozi", users[U_NAME].tolist(), key="manage_user")
            st.text_input("Ijambo ry'ibanga rishya", key="reset_pw")
            st.button("Hindura ijambo ry'ibanga", on_click=reset_pw, width="stretch")
            is_on = users.loc[users[U_NAME] == who, U_ON].iloc[0] == "yego"
            st.button("Hagarika konti" if is_on else "Subiza konti", on_click=toggle_user, width="stretch")

# ---------- Konti yanjye (abakozi) ----------
if not OWNER:
    with tabs["Konti"]:
        st.subheader("Konti yanjye")
        st.write(f"Winjiye nka: **{st.session_state.user}**")
        flash = st.session_state.pop("flash_me", None)
        if flash:
            (st.success if flash[0] == "ok" else st.error)(flash[1])
        st.text_input("Ijambo ry'ibanga risanzweho", type="password", key="cur_pw")
        st.text_input("Ijambo ry'ibanga rishya", type="password", key="my_pw")
        st.text_input("Subiramo ijambo ry'ibanga rishya", type="password", key="my_pw2")
        st.button("Hindura ijambo ry'ibanga", type="primary", on_click=change_own_pw, width="stretch")

# ---------- Gukosora (nyiri icumbi gusa) ----------
if OWNER:
    with tabs["Gukosora"]:
        st.subheader("Gusiba inyandiko yanditse nabi")
        if df.empty:
            st.info("Nta nyandiko zihari.")
        else:
            last = df.tail(30).iloc[::-1]
            options = {
                f"{r['Itariki']} · {r['Izina']} · {fmt(r['Igiciro cyose'])}": i for i, r in last.iterrows()
            }
            pick = st.selectbox("Hitamo inyandiko", list(options))
            ok = st.checkbox("Nemeza ko nshaka kuyisiba")
            if st.button("Siba", disabled=not ok, width="stretch"):
                delete(options[pick])
                st.session_state.flash = ("ok", "Inyandiko yasibwe.")
                st.rerun()

st.divider()
if st.button("Sohoka", width="stretch"):
    st.session_state.clear()
    st.rerun()
