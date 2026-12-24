"""RecoverIQ demo. Run:  streamlit run app.py

Screen 1 notes an unclear payment, screen 2 shows possible double payments,
screen 3 finds old payments. Entries live only in the visitor's own session."""
from pathlib import Path
import pandas as pd
import streamlit as st
from cash_rule import cash_then_upi
from detector import detect
from texts import reasons, text

HERE = Path(__file__).parent
DATA = HERE / "demo_data" if (HERE / "demo_data").exists() else HERE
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
def show(html):
    """Our own designed blocks. Only fixed texts and numbers go in here."""
    st.html(html)

def bold(line):
    """**word** becomes bold inside our blocks."""
    parts = line.split("**")
    return "".join(f"<b>{p}</b>" if n % 2 else p for n, p in enumerate(parts))

show(f"<style>{(HERE / 'style.css').read_text(encoding='utf-8')}</style>")
hindi = st.toggle("हिंदी", key="hindi")
t = lambda key, **k: text(key, hindi, **k)
clock = lambda x: x.strftime("%I:%M %p").lstrip("0")
rupees = lambda a: f"₹{a:,}"
note = lambda line, kind="": show(f"<div class='note {kind}'>{bold(line)}</div>")
head = lambda title, sub="": show(f"<div class='h'>{title}</div>" + (f"<div class='p'>{sub}</div>" if sub else ""))

show(f"<div class='cover'><b>RecoverIQ</b><span>{t('tag')}</span></div>")
show(f"<div class='sim'>{t('sim')}</div>")

names = {k: t(k) for k in ("counter", "check", "search")}
if waiting:
    names["check"] += f" ({len(waiting)})"
with st.container(horizontal=True, gap="small", key="nav"):
    for k, label in names.items():
        st.button(label, key=f"nav_{k}", on_click=go, args=(k,), width="stretch", type="primary" if S.screen == k else "secondary")


# ---------- screen 1 ----------
def counter_screen():
    if waiting:
        with st.container(horizontal=True, vertical_alignment="center", key="bell"):
            show(f"<div class='bell'><i>{len(waiting)}</i>{t('one') if len(waiting) == 1 else t('alert', n=len(waiting))}</div>")
            st.button(t("open"), key="see_now", on_click=go, args=("check",))
    with st.container(key="page"):
        head(t("c_title"), t("c_help"))
        st.number_input(t("amount"), min_value=1, max_value=200000, value=1250, step=1, key="amount")
        st.button(t("save"), key="save", type="primary", on_click=save_problem, width="stretch")
        if not S.last:
            return
        note(t("saved", a=f"{S.last['amount']:,}", t=clock(S.last["logged_at"])), "ok")
        show(f"<div class='kind'>{t('ask')}</div>")
        phone = row()
        for k in ("processing", "failed", "success"):
            phone.button(t(k), key=f"ph_{k}", on_click=S.__setitem__, args=("phone", k), width="stretch", type="primary" if S.phone == k else "secondary")
        if S.phone:
            note(t("g_" + S.phone), "gold")
        more = row()
        more.button(t("cash"), on_click=take_cash, disabled=S.last["cash"], width="stretch")
        more.button(t("undo_log"), on_click=remove_entry, disabled=S.paid_again or S.arrived, width="stretch")
        if S.last["cash"]:
            note(t("cash_ok"), "ok")


# ---------- screen 2 ----------
def card(i):
    double = i["kind"] == "double"
    gap = int(abs((i["t2"].floor("min") - i["t1"].floor("min")).total_seconds()) // 60)   # matches the times shown
    slip = lambda label, when: f"<div class='slip'><small>{label}</small><b>{clock(when)}</b><em>{rupees(i['amount'])}</em></div>"
    why = [w for w in reasons(i["why"], hindi) if not w[0].isdigit()] if double else [t("why_cash")]
    with st.container(key=f"card_{i['id']}"):
        show(f"<div class='kind'>{t('possible' if double else 'possible_cash')}</div><div class='amt'>{rupees(i['amount'])}</div>"
             f"<div class='pair'>{slip(t('first' if double else 'cash_at'), i['t1'])}<div class='gap'>{t('gap', m=gap)}</div>{slip(t('second' if double else 'upi_at'), i['t2'])}</div>"
             f"<div class='why'>{t('why')}<ul>{''.join(f'<li>{w}</li>' for w in why)}</ul></div>")
        choice = row()
        for v in ("same", "separate", "unsure"):
            choice.button(t(v), key=f"{v}_{i['id']}", on_click=answer, args=(i["id"], v), width="stretch",
                          type="primary" if S.answers.get(i["id"]) == v else "secondary")

def check_screen():
    head(t("k_title"))
    if not waiting:
        note(t("none"), "ok")
    for i in waiting:
        card(i)
    by = lambda v: [i for i in items if S.answers.get(i["id"]) == v]
    if by("same"):
        head(t("todo_return"))
        for i in by("same"):
            with st.container(key=f"card_ret_{i['id']}"):
                show(f"<div class='amt'>{rupees(i['amount'])}</div><div class='p'>{t('return_help', a=format(i['amount'], ','))}</div>")
                act = row()
                act.button(t("returned"), key=f"ret_{i['id']}", type="primary", on_click=answer, args=(i["id"], "returned"), width="stretch")
                act.button(t("undo"), key=f"un_{i['id']}", on_click=undo, args=(i["id"],), width="stretch")
    if by("unsure"):
        head(t("unsure"))
        for i in by("unsure"):
            card(i)
    finished = by("returned") + by("separate")
    if finished:
        with st.container(key="page"):
            head(t("done"))
            for i in finished:
                with st.container(horizontal=True, vertical_alignment="center"):
                    show(f"<div class='p'><b>{rupees(i['amount'])}</b> <span class='good'>{t(S.answers[i['id']])}</span></div>")
                    st.button(t("undo"), key=f"un_{i['id']}", on_click=undo, args=(i["id"],))


# ---------- screen 3 ----------
def search_screen():
    with st.container(key="page"):
        head(t("s_title"))
        a, b = st.columns(2)
        amount = a.number_input(t("amount"), min_value=1, max_value=200000, value=S.last["amount"] if S.last else 1250, step=1, key="find_amount")
        day = pd.Timestamp(b.date_input(t("day"), value=today.date(), min_value=base_tx.time.min().date(), max_value=today.date(), key="find_day", format="DD/MM/YYYY"))
        hit = tx[(tx.amount == amount) & (tx.time.dt.normalize() == day)].sort_values("time")
        if hit.empty:
            note(t("nothing", a=f"{amount:,}"))
        else:
            lines = "".join(f"<tr><td>{clock(h.time)}</td><td class='{'good' if h.status == 'SUCCESS' else 'bad'}'>{t('success' if h.status == 'SUCCESS' else 'failed')}</td><td>{h.ref[-4:]}</td></tr>" for h in hit.itertuples())
            show(f"<div class='kind'>{t('found', n=int((hit.status == 'SUCCESS').sum()), a=format(amount, ','))}</div>"
                 f"<table class='khata'><tr><th>{t('col_time')}</th><th>{t('col_status')}</th><th>{t('col_ref')}</th></tr>{lines}</table>")
            note(t("s_note"), "gold")
        for e in log[(log.amount == amount) & (log.logged_at.dt.normalize() == day)].itertuples():
            show(f"<div class='p'>{t('logged', t=clock(e.logged_at))}</div>")


{"counter": counter_screen, "check": check_screen, "search": search_screen}[S.screen]()


# ---------- demo controls ----------
with st.container(key="demo"):
    done = bool(S.last) and S.arrived and (S.paid_again or S.last["cash"])
    step = "next1" if not S.last else "next3" if done else "next2"
    show(f"<div class='demo'><b>{t('demo')}</b><span>{t('clock')}: {S.now:%d %b %Y}, {clock(S.now)}</span><span>{t(step)}</span></div>")
    if S.last:
        amt = f"{S.last['amount']:,}"
        then = row()
        then.button(t("d_again", a=amt), on_click=money_arrives, args=("paid_again", 4), disabled=S.paid_again or S.last["cash"], width="stretch")
        then.button(t("d_late", a=amt), on_click=money_arrives, args=("arrived", 6), disabled=S.arrived, width="stretch")
        if done and not any(i["amount"] == S.last["amount"] for i in items):
            note(t("d_common", a=amt))
    st.button(t("reset"), on_click=reset)
