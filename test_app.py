"""Clicks through the app like a user. Run: python test_app.py"""
import pandas as pd
from streamlit.testing.v1 import AppTest
from cash_rule import cash_then_upi
from texts import T, REASONS

def start():
    a = AppTest.from_file("app.py", default_timeout=60).run(); assert not a.exception; return a
def click(a, label):
    b = [x for x in a.button if x.label.startswith(label)]; assert b, (label, [x.label for x in a.button])
    a = b[0].click().run(); assert not a.exception, a.exception; return a
def words(a): return " ".join(str(x.value) for k in ("markdown", "header", "subheader", "info", "success", "caption") for x in getattr(a, k)) + " ".join(x.proto.body for x in a.get("html") if "<style>" not in x.proto.body)

def test_double_payment_story():
    a = start(); before = len(a.session_state.answers)
    a = click(a, "Save"); a = click(a, "Processing"); assert "Don't assume it failed" in words(a)
    a = click(a, "Customer pays"); a = click(a, "To check"); assert "₹1,250" not in words(a)      # one payment is not a double
    a = click(a, "The first"); assert "₹1,250" in words(a) and "Possible double payment" in words(a)
    k = [b for b in a.button if b.key and b.key.startswith("same_") and "T99" in b.key][0]; a = k.click().run()
    assert "Return ₹1,250" in words(a); a = click(a, "Money returned"); assert "Money returned" in words(a)
    a = click(a, "Search"); assert "₹1,250: 2 successful" in words(a)
def test_cash_story():
    a = click(click(start(), "Save"), "Cash taken"); a = click(a, "The first"); a = click(a, "To check"); assert "Cash taken, and a UPI payment came too" in words(a)
def test_earlier_item_waits_from_start(): assert "₹434" in words(click(start(), "To check"))
def test_common_amount_is_explained():
    a = start(); a.number_input(key="amount").set_value(152).run(); a = click(click(click(a, "Save"), "Customer pays"), "The first"); assert "common amount" in words(a)
def test_reset_clears_everything():
    a = click(click(click(start(), "Save"), "Customer pays"), "Reset"); assert a.session_state.new_tx == [] and a.session_state.last is None
def test_hindi_on_every_screen():
    a = start(); a = a.toggle[0].set_value(True).run(); a = click(a, "सेव"); a = click(a, "जाँच"); assert "शायद डबल पेमेंट" in words(a) and "min apart" not in words(a); a = click(a, "खोजें")
def test_remove_entry(): a = click(click(start(), "Save"), "Remove"); assert a.session_state.new_log == []
def test_cash_rule_ignores_common_amounts_and_no_cash():
    tx = pd.DataFrame([dict(ref=str(i), time=pd.Timestamp("2026-11-01 08:00") + pd.Timedelta(minutes=5 * i), amount=20, status="SUCCESS", payer="", bill="") for i in range(150)])
    log = pd.DataFrame([dict(log_id="x", logged_at=pd.Timestamp("2026-11-01 10:00"), amount=20, cash=True)])
    assert cash_then_upi(tx, log).empty and cash_then_upi(tx, log.assign(cash=False)).empty
def test_all_text_has_both_languages(): assert all(len(v) == 2 and all(v) for v in T.values())

if __name__ == "__main__":
    bad = 0
    for n, f in [x for x in globals().items() if x[0].startswith("test_")]:
        try: f(); print("PASS", n)
        except Exception as e: bad += 1; print("FAIL", n, repr(e)[:400])
    print(bad, "failed"); raise SystemExit(bad > 0)
