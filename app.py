"""RecoverIQ demo. Run:  streamlit run app.py

Screen 1 notes an unclear payment, screen 2 shows possible double payments,
screen 3 finds old payments. Entries live only in the visitor's own session."""
from pathlib import Path
import pandas as pd
import streamlit as st
from cash_rule import cash_then_upi
from detector import detect
from texts import reasons, text

DATA = Path(__file__).parent / "demo_data"
START = pd.Timestamp("2026-11-18 19:40")
S = st.session_state
st.set_page_config(page_title="RecoverIQ demo", page_icon="🧾", layout="centered")


# ---------- data ----------
@st.cache_data
def load():
    tx = pd.read_csv(DATA / "transactions.csv", dtype={"payer": str, "bill": str}, parse_dates=["time"])
    log = pd.read_csv(DATA / "counter_log.csv", parse_dates=["logged_at"])
    return tx, log.assign(cash=False)


@st.cache_data(max_entries=50)
def find(tx, log):
    pairs = detect(tx, log)
    return pairs[pairs.tier != "D"], cash_then_upi(tx, log)


def reset():
    S.new_tx, S.new_log, S.answers, S.now, S.last, S.paid_again, S.arrived = [], [], {}, START, None, False, False
    S.screen, S.phone = "counter", None


if "new_tx" not in S:
    reset()

base_tx, base_log = load()
tx = pd.concat([base_tx, pd.DataFrame(S.new_tx)], ignore_index=True) if S.new_tx else base_tx
log = pd.concat([base_log, pd.DataFrame(S.new_log)], ignore_index=True) if S.new_log else base_log
pairs, cash = find(tx, log)
today = S.now.normalize()

items = [dict(id=f"{p.ref_a}-{p.ref_b}", kind="double", amount=int(p.amount), t1=p.time_a, t2=p.time_b, why=p.reasons)
         for p in pairs.itertuples() if p.time_b.normalize() == today]
items += [dict(id=f"cash-{c.log_id}", kind="cash", amount=int(c.amount), t1=c.logged_at, t2=c.time, why=None)
          for c in cash.itertuples() if c.time.normalize() == today]
waiting = [i for i in items if i["id"] not in S.answers]


def row():
    """Buttons side by side, also on a phone."""
    return st.container(horizontal=True, gap="small")


# ---------- actions ----------
def save_problem():
    S.last = dict(log_id=f"NEW{len(S.new_log) + 1}", logged_at=S.now, amount=int(S.amount), cash=False)
    S.new_log = S.new_log + [S.last]
    S.phone, S.paid_again, S.arrived = None, False, False

def take_cash():
    S.last = {**S.last, "cash": True}
    S.new_log = S.new_log[:-1] + [S.last]

def remove_entry():
    S.new_log, S.last = S.new_log[:-1], None

def money_arrives(flag, minutes):
    S.now = S.now + pd.Timedelta(minutes=minutes)
    S.new_tx = S.new_tx + [dict(ref=f"T99{len(S.new_tx) + 1:08d}", time=S.now, amount=S.last["amount"], status="SUCCESS", payer=None, bill=None)]
    S[flag] = True

def answer(item_id, value):
    S.answers = {**S.answers, item_id: value}

def undo(item_id):
    S.answers = {k: v for k, v in S.answers.items() if k != item_id}

def go(screen):
    S.screen = screen


# ---------- top of page ----------
hindi = st.toggle("हिंदी", key="hindi")
t = lambda key, **k: text(key, hindi, **k)
clock = lambda x: x.strftime("%I:%M %p").lstrip("0")
rupees = lambda a: f"₹{a:,}"
st.subheader("RecoverIQ", anchor=False)
st.caption(f"⚠️ {t('sim')}")

names = {k: t(k) for k in ("counter", "check", "search")}
if waiting:
    names["check"] += f" ({len(waiting)})"
nav = row()
for k, label in names.items():
    nav.button(label, key=f"nav_{k}", on_click=go, args=(k,), width="stretch", type="primary" if S.screen == k else "secondary")


# ---------- screen 1 ----------
def counter_screen():
    if waiting:
        with st.container(border=True):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.markdown(f"**{t('alert', n=len(waiting))}**")
            b.button(t("open"), on_click=go, args=("check",), width="stretch")
    st.subheader(t("c_title"))
    st.write(t("c_help"))
    st.number_input(t("amount"), min_value=1, max_value=200000, value=1250, step=1, key="amount")
    st.button(t("save"), type="primary", on_click=save_problem, width="stretch")
    if not S.last:
        return
    st.success(t("saved", a=f"{S.last['amount']:,}", t=clock(S.last["logged_at"])))
    st.markdown(f"**{t('ask')}**")
    phone = row()
    for k in ("processing", "failed", "success"):
        phone.button(t(k), key=f"ph_{k}", on_click=S.__setitem__, args=("phone", k), width="stretch", type="primary" if S.phone == k else "secondary")
    if S.phone:
        st.info(t("g_" + S.phone))
    more = row()
    more.button(t("cash"), on_click=take_cash, disabled=S.last["cash"], width="stretch")
    more.button(t("undo_log"), on_click=remove_entry, disabled=S.paid_again or S.arrived, width="stretch")
    if S.last["cash"]:
        st.info(t("cash_ok"))


# ---------- screen 2 ----------
def card(i):
    double = i["kind"] == "double"
    with st.container(border=True):
        st.markdown(f"**{t('possible' if double else 'possible_cash')}**")
        st.header(rupees(i["amount"]), anchor=False)
        times = row()
        times.metric(t("first" if double else "cash_at"), clock(i["t1"]))
        times.metric(t("second" if double else "upi_at"), clock(i["t2"]))
        why = reasons(i["why"], hindi) if double else [t("why_cash")]
        st.markdown(f"**{t('why')}**\n\n" + "\n".join(f"- {w}" for w in why))
        choice = row()
        for v in ("same", "separate", "unsure"):
            choice.button(t(v), key=f"{v}_{i['id']}", on_click=answer, args=(i["id"], v), width="stretch",
                       type="primary" if S.answers.get(i["id"]) == v else "secondary")

def check_screen():
    st.subheader(t("k_title"))
    if not waiting:
        st.success(t("none"))
    for i in waiting:
        card(i)
    by = lambda v: [i for i in items if S.answers.get(i["id"]) == v]
    if by("same"):
        st.subheader(t("todo_return"))
        for i in by("same"):
            with st.container(border=True):
                st.write(t("return_help", a=f"{i['amount']:,}"))
                a, b = st.columns(2)
                a.button(t("returned"), key=f"ret_{i['id']}", type="primary", on_click=answer, args=(i["id"], "returned"), width="stretch")
                b.button(t("undo"), key=f"un_{i['id']}", on_click=undo, args=(i["id"],), width="stretch")
    if by("unsure"):
        st.subheader(t("unsure"))
        for i in by("unsure"):
            card(i)
    if by("returned") + by("separate"):
        st.subheader(t("done"))
        for i in by("returned") + by("separate"):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.write(f"{rupees(i['amount'])}, {clock(i['t2'])}: {t(S.answers[i['id']])}")
            b.button(t("undo"), key=f"un_{i['id']}", on_click=undo, args=(i["id"],), width="stretch")


# ---------- screen 3 ----------
def search_screen():
    st.subheader(t("s_title"))
    a, b = st.columns(2)
    amount = a.number_input(t("amount"), min_value=1, max_value=200000, value=S.last["amount"] if S.last else 1250, step=1, key="find_amount")
    day = pd.Timestamp(b.date_input(t("day"), value=today.date(), min_value=base_tx.time.min().date(), max_value=today.date(), key="find_day", format="DD/MM/YYYY"))
    hit = tx[(tx.amount == amount) & (tx.time.dt.normalize() == day)].sort_values("time")
    if hit.empty:
        st.info(t("nothing", a=f"{amount:,}"))
    else:
        st.subheader(t("found", n=int((hit.status == "SUCCESS").sum()), a=f"{amount:,}"))
        st.table(pd.DataFrame({t("col_time"): hit.time.map(clock), t("col_status"): hit.status.map({"SUCCESS": t("success"), "FAILED": t("failed")}),
                               t("col_ref"): hit.ref.str[-4:]}).set_index(t("col_time")))
        st.caption(t("s_note"))
    for e in log[(log.amount == amount) & (log.logged_at.dt.normalize() == day)].itertuples():
        st.write(t("logged", t=clock(e.logged_at)))


{"counter": counter_screen, "check": check_screen, "search": search_screen}[S.screen]()


# ---------- demo controls ----------
st.divider()
with st.expander(t("demo"), expanded=True):
    st.caption(f"{t('clock')}: {S.now:%d %b %Y}, {clock(S.now)}. {t('demo_help')}")
    if S.last:
        amt = f"{S.last['amount']:,}"
        a, b = st.columns(2)
        a.button(t("d_again", a=amt), on_click=money_arrives, args=("paid_again", 4), disabled=S.paid_again or S.last["cash"], width="stretch")
        b.button(t("d_late", a=amt), on_click=money_arrives, args=("arrived", 6), disabled=S.arrived, width="stretch")
        done = S.arrived and (S.paid_again or S.last["cash"])
        if done and not any(i["amount"] == S.last["amount"] for i in items):
            st.info(t("d_common", a=amt))
    st.button(t("reset"), on_click=reset)
