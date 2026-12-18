"""New Eden Lodge - Porogaramu yo gucunga icumbi (Streamlit, Ikinyarwanda)."""
import hmac
import os
import re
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


@st.cache_resource
def get_ws():
    import gspread
    from google.oauth2.service_account import Credentials

    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    sh = gspread.authorize(creds).open_by_key(st.secrets["sheet_id"])
    try:
        ws = sh.worksheet("Abashyitsi")
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet("Abashyitsi", rows=2000, cols=len(COLUMNS))
    if not ws.row_values(1):
        ws.append_row(COLUMNS)
    return ws


def load():
    if USE_SHEETS:
        df = pd.DataFrame(get_ws().get_all_records(), columns=COLUMNS)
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
        get_ws().append_row(row, value_input_option="RAW")
    else:
        pd.DataFrame([row], columns=COLUMNS).to_csv(
            LOCAL_FILE, mode="a", header=not os.path.exists(LOCAL_FILE), index=False
        )


def delete(pos):
    if USE_SHEETS:
        get_ws().delete_rows(pos + 2)
    else:
        df = pd.read_csv(LOCAL_FILE)
        df.drop(index=pos).to_csv(LOCAL_FILE, index=False)


# ---------- Kwinjira (PIN) ----------
OWNER_PIN, STAFF_PIN = secret("owner_pin"), secret("staff_pin")
DEMO = OWNER_PIN is None or STAFF_PIN is None
if DEMO:
    OWNER_PIN, STAFF_PIN = "1234", "0000"

if "role" not in st.session_state:
    banner()
    st.subheader("Injira")
    pin = st.text_input("Shyiramo umubare w'ibanga (PIN)", type="password", max_chars=12)
    if st.button("Injira", type="primary", width="stretch"):
        if hmac.compare_digest(pin, str(OWNER_PIN)):
            st.session_state.role = "owner"
            st.rerun()
        elif hmac.compare_digest(pin, str(STAFF_PIN)):
            st.session_state.role = "staff"
            st.rerun()
        else:
            st.error("PIN siyo. Ongera ugerageze.")
    if DEMO:
        st.info("Uburyo bwo kugerageza: PIN ya nyiri icumbi ni 1234, iy'umukozi ni 0000.")
    st.stop()

OWNER = st.session_state.role == "owner"
ROLE_NAME = "Nyiri icumbi" if OWNER else "Umukozi"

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


labels = ["Andika", "Abashyitsi", "Ubutumwa", "Isuku"]
if OWNER:
    labels = ["Andika", "Amafaranga", "Abashyitsi", "Ubutumwa", "Isuku", "Gukosora"]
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
