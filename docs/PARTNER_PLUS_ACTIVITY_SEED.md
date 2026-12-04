# Partner Brand Plus activity seed

Idempotent seed so the **4 main FitMe partners** look like real Brand Plus customers with coherent **engagement** funnels (not too pretty, not empty).

## Partners

| Brand | Role | Notes |
|-------|------|-------|
| **XIII Elements** | Streetwear hero | Recent Plus-window top-up |
| **HOWS** | Catalog scale | Recent Plus-window top-up |
| **Mental Lab** | Newer Plus | Full ~3–4 week funnel |
| **GODMOTHER** | Boutique Plus | Smaller SKU set → smaller funnel |

## What gets written

**Engagement only** — this seed must **not** invent PayOS money:

- Analytics: `PRODUCT_VIEWED`, `RECOMMENDATION_GENERATED`, `TRY_ON_*`, `BUY_CLICKED`, likes/compares (`metadata.seed = partner-plus-v1`)
- `try_on_requests` / `try_on_items` (drives brand dashboard **tryOnAttempts**)
- `buy_click_events` (`source_page = /discover#partner-plus-v1`) + `brand_leads` (+ some `confirmed_sold_at`)
- Cleanup: deletes leftover `brand_billing_orders` with `payos_payment_link_id LIKE 'seed:partner-plus-v1:%'`

Real Brand Plus revenue stays in `brand_billing_orders` / `brand_subscriptions` from live PayOS webhooks (e.g. 4 × 499.500đ voucher 50%).

Re-run wipes only this engagement cohort, then re-inserts.

## Design rates (approx.)

| Metric | Band |
|--------|------|
| CTR (buy / view) | ~12–16% |
| Try → buy | ~15–40% (brand-size dependent) |
| Lead / buy click | ~65–75% (consent) |
| Sold / lead | ~20–30% |
| Try success | ~81–86% |

XIII/HOWS get a **recent top-up** (Plus period) on top of older overview/demo data. Mental Lab / GODMOTHER get a full ~3–4 week funnel so dashboards are not empty after buying Plus.

## Apply on Oracle

```bash
cd /opt/fitme
git pull --ff-only origin main   # or scp scripts
chmod +x deploy/oracle/scripts/apply-partner-plus-activity.sh
./deploy/oracle/scripts/apply-partner-plus-activity.sh
```

Scripts:

- `deploy/oracle/scripts/seed-partner-plus-activity.py`
- `deploy/oracle/scripts/apply-partner-plus-activity.sh`

## Related

Overview seed (`seed-overview-activity.py`) also treats these four as partners for future re-applies (`PARTNER_PICK_WEIGHTS`).

Admin commerce “doanh thu thật” excludes `mock-%` and `seed:%` payment link ids (`BillingCommerceService`).
