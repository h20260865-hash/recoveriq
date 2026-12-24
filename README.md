# RecoverIQ

A proposed feature for merchant payment apps, shown as a working prototype.
**All data is simulated. It is not connected to UPI or any bank.**

| Screen | Problem | What it does |
|---|---|---|
| 1 Counter | The customer says "paid" but the shop cannot see it | Notes the amount and suggests the next step |
| 2 To check | A double payment nobody noticed | Shows both payments with a reason; the shopkeeper decides |
| 3 Search | The customer returns and says "I paid twice" | Finds payments by amount and day |

## Run
    pip install -r requirements.txt
    streamlit run app.py

## One-minute demo
1. Counter: save ₹1250, choose Processing.
2. Demo controls: customer pays again, then the first payment arrives late.
3. To check: read the reasons, choose Same purchase, then Money returned.
4. Search: ₹1250, today.

## Files
- `app.py` screens, `style.css` the look, `texts.py` all wording in English and Hindi
- `detector.py` rules for possible double UPI payments
- `cash_rule.py` cash taken, and the UPI payment also arrived (new, not yet scored on the large dataset)
- `transactions.csv`, `counter_log.csv` one simulated supermarket, 1 September to 18 November 2026
- `test_app.py` clicks through the app: `python test_app.py`

## Limits
- It cannot confirm that money arrived, send refunds or catch every double payment.
- Common amounts are not alerted, because they are often different customers.
- Entries are kept only for the current visit. Refreshing the page starts again.

Built with the help of Claude (AI).
