"""Cut ONE simulated supermarket out of the development data for the demo app.
Needs the full recoveriq/data_v2 folder; the app itself only needs demo_data."""
from pathlib import Path
import pandas as pd
SHOP, NOW = "S051", "2026-11-18 19:40:00"
src = Path(__file__).parent.parent / "recoveriq/data_v2/main/development"
out = Path(__file__).parent / "demo_data"
t = pd.read_csv(src / "transactions.csv", dtype={"payer": str, "bill": str})
t[(t.shop_id == SHOP) & (t.time <= NOW)].drop(columns="shop_id").to_csv(out / "transactions.csv", index=False)
l = pd.read_csv(src / "counter_log.csv")
l[(l.shop_id == SHOP) & (l.logged_at <= NOW)].drop(columns="shop_id").to_csv(out / "counter_log.csv", index=False)
