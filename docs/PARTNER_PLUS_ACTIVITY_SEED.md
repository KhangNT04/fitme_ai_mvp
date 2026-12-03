# Partner Brand Plus activity seed

Idempotent seed so the **4 main FitMe partners** look like real Brand Plus customers with coherent funnels (not too pretty, not empty).

## Partners

| Brand | Role | Plus window (seed) | Notes |
|-------|------|--------------------|-------|
| **XIII Elements** | Streetwear hero | 2026-11-05 → 2027-01-04 | Renewed (2 PAID orders) |
| **HOWS** | Catalog scale | 2026-11-05 → 2027-01-04 | Renewed (2 PAID orders) |
| **Mental Lab** | Newer Plus | 2026-12-03 → 2027-01-02 | First month ~20% soft launch |
| **GODMOTHER** | Boutique Plus | 2026-12-03 → 2027-01-02 | Smaller SKU set → smaller funnel |

## What gets written

- `brand_subscriptions` ACTIVE + `brand_billing_orders` PAID (marker `payos_payment_link_id = seed:partner-plus-v1:…`)
- Analytics: `PRODUCT_VIEWED`, `RECOMMENDATION_GENERATED`, `TRY_ON_*`, `BUY_CLICKED`, likes/compares (`metadata.seed = partner-plus-v1`)
- `try_on_requests` / `try_on_items` (drives brand dashboard **tryOnAttempts**)
- `buy_click_events` (`source_page = /discover#partner-plus-v1`) + `brand_leads` (+ some `confirmed_sold_at`)

Re-run wipes only this cohort, then re-inserts.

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
