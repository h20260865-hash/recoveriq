"""Cash was taken for an unclear UPI payment. Did that UPI payment arrive after all?
This is NOT a duplicate UPI payment, so it is kept apart from detector.py."""
import pandas as pd
from detector import LATE, OPEN_MIN, RARE, clean

BEFORE = 10   # minutes: the payment may have arrived, unseen, just before the entry


def cash_then_upi(tx, log):
    """One row per cash entry that has a matching UPI payment."""
    cols = ["log_id", "ref", "amount", "logged_at", "time"]
    cash = log[log.cash.eq(True)]
    if cash.empty:
        return pd.DataFrame(columns=cols)
    good = clean(tx)
    days = max((good.time.max() - good.time.min()).days + 1, 1)
    out, used = [], set()
    for e in cash.itertuples():
        when = pd.Timestamp(e.logged_at)
        same = good[good.amount == e.amount]
        expected = max(len(same) - 1, 0) / (days * OPEN_MIN) * (BEFORE + LATE)
        near = same[(same.time >= when - pd.Timedelta(minutes=BEFORE)) & (same.time <= when + pd.Timedelta(minutes=LATE))]
        near = near[~near.ref.isin(used)]
        if len(near) and expected < RARE:      # a common amount could be anyone's payment
            p = near.iloc[0]; used.add(p.ref)
            out.append((e.log_id, p.ref, e.amount, when, p.time))
    return pd.DataFrame(out, columns=cols)
