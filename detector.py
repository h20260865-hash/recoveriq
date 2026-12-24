"""
RecoverIQ detector: ranks POSSIBLE double UPI payments and explains each one.

Uses only what a shop could see: transactions, its own counter log, its own history.
Tiers are an order for checking, not a probability. The shopkeeper always decides.

  A  Strong  alert now
  B  Likely  alert now
  C  Check   show in the daily list
  D  Weak    never shown; can be found by searching
"""
import numpy as np
import pandas as pd

LATE = 120           # minutes: a stuck payment may be credited up to 2 hours later
CLOSE = 2            # minutes: "very close together"
TAP_BACK = 30        # a counter entry may be made up to 30 min after the payment
RARE = 0.10          # "uncommon amount": fewer than 0.1 such payments expected by chance
BUSY_REPEATS = 0.005 # shop where over 0.5% of payments are quick repeats, e.g. a tea stall
MIN_HISTORY = 200    # payments needed before judging a shop's repeat habit
OPEN_MIN = 14 * 60   # minutes a shop is open each day

COLS = ["tier", "ref_a", "ref_b", "amount", "time_a", "time_b", "gap_min", "expected_by_chance", "reasons"]


def clean(tx):
    """One row per reference, successful payments only."""
    tx = tx.copy()
    tx["time"] = pd.to_datetime(tx["time"])
    tx[["payer", "bill"]] = tx[["payer", "bill"]].fillna("")
    tx = tx.drop_duplicates("ref")
    return tx[tx.status == "SUCCESS"].sort_values(["time", "ref"]).reset_index(drop=True)


def _pairs(rows, keys):
    """Pair each payment with the previous one in the same group."""
    rows = rows.sort_values(keys + ["time", "ref"])
    prev = rows.groupby(keys).ref.shift(1)
    return [(a, b) for a, b in zip(prev, rows.ref) if isinstance(a, str)]


def detect(tx, log=None):
    """Run for ONE shop. Returns one row per candidate pair, best first."""
    good = clean(tx)
    if good.empty:
        return pd.DataFrame(columns=COLS)
    at = good.set_index("ref")
    time, payer, bill, amount = (at[c].to_dict() for c in ("time", "payer", "bill", "amount"))
    days = max((good.time.max() - good.time.min()).days + 1, 1)
    # How common is this amount here? The two payments being compared are left out.
    per_min = ((good.amount.value_counts() - 2).clip(lower=0) / (days * OPEN_MIN)).to_dict()

    def gap(a, b):
        return abs((time[b] - time[a]).total_seconds()) / 60

    # Candidates from the payment history alone
    same_bill = set(_pairs(good[good.bill != ""], ["bill", "amount"]))
    same_payer = {p for p in _pairs(good[good.payer != ""], ["payer", "amount"]) if gap(*p) <= LATE}
    different_bill = lambda a, b: bill[a] and bill[b] and bill[a] != bill[b]
    same_payer = {p for p in same_payer if not different_bill(*p)}
    known = (good.payer != "").sum()
    quick_repeats = sum(gap(*p) <= 30 for p in same_payer) / known if known >= MIN_HISTORY else 0

    # Candidates from the counter log: same amount, credited around the entry
    tapped = {}
    groups = {a: (g.time.values, g.ref.values) for a, g in good.groupby("amount")}
    for entry in ([] if log is None else log.itertuples()):
        if entry.amount not in groups:
            continue
        t, r = groups[entry.amount]
        m = (t - np.datetime64(pd.Timestamp(entry.logged_at))) / np.timedelta64(1, "m")
        near = r[(m >= -TAP_BACK) & (m <= LATE)]
        for a, b in zip(near, near[1:]):                       # neighbours in time
            if not different_bill(a, b):
                tapped.setdefault((a, b), entry.logged_at)
        for a, b in same_payer:                                # same person, others in between
            if a in near and b in near:
                tapped.setdefault((a, b), entry.logged_at)

    out = []
    for a, b in same_bill | same_payer | set(tapped):
        g, tap = gap(a, b), (a, b) in tapped
        chance = per_min[amount[a]] * (TAP_BACK + LATE if tap else max(g, 1))
        rare = chance < RARE
        person = "same" if payer[a] and payer[a] == payer[b] else "hidden" if not (payer[a] and payer[b]) else "different"
        why = []
        if (a, b) in same_bill:
            tier = "A"; why.append("Two payments for the same bill")
        elif person == "same" and tap:
            tier = "A" if rare else "B"      # a common amount can match by coincidence
        elif person == "same":
            tier = "C" if quick_repeats < BUSY_REPEATS or g <= CLOSE else "D"
        elif person == "hidden":
            tier = "B" if rare else "D"
        else:
            tier = "C" if rare else "D"
        if tap:
            why.append("You logged a payment problem for this amount")
        why.append({"same": "Same person paid both", "hidden": "Payer not shown for one or both",
                    "different": "Paid from two different accounts"}[person])
        why.append(f"{g:.0f} min apart" if g >= 1 else "Less than a minute apart")
        why.append("Uncommon amount in this shop" if rare else "Common amount in this shop")
        out.append((tier, a, b, amount[a], time[a], time[b], round(g, 1), round(chance, 3), "; ".join(why)))
    return pd.DataFrame(out, columns=COLS).sort_values(["tier", "expected_by_chance", "gap_min"]).reset_index(drop=True)

