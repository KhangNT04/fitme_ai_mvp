# Admin System Overview activity seed

Fills **Sức khỏe nền tảng** (AI consultations / AI try-on), **Thư viện ảnh phối đồ**, and brand-portal funnels so the live admin + partner dashboards reflect plausible usage — biased toward Plus partners **XIII Elements**, **HOWS**, **Mental Lab**, and **GODMOTHER**.

For Brand Plus subscriptions + lead/sold funnels specific to those four shops, also run [`PARTNER_PLUS_ACTIVITY_SEED.md`](./PARTNER_PLUS_ACTIVITY_SEED.md).

## How metrics are computed

| Dashboard card / metric | Source |
|-------------------------|--------|
| Tư vấn AI | `analytics_events.event_type = 'RECOMMENDATION_GENERATED'` |
| Thử mặc AI | `analytics_events.event_type = 'TRY_ON_STARTED'` |
| Try-on monitoring “preview đã tạo” | `analytics_events.event_type = 'TRY_ON_GENERATED'` |
| Tổng ảnh / 7 ngày / user có ảnh | `outfit_gallery_images` (`deleted_at IS NULL`) |
| Brand / SP chờ duyệt | `brands.status = 'PENDING'`, `products.status = 'PENDING_REVIEW'` |
| Brand views / CTR | `PRODUCT_VIEWED`, `BUY_CLICKED` |
| Brand try-on customers / funnel | `TRY_ON_GENERATED` (+ `metadata.brandIds`) · `buy_click_events` · `brand_leads` |
| Demand insights | `OUTFIT_LIKED` / `OUTFIT_DISLIKED` |
| Hesitation | `SIZE_COMPARED` / `COLOR_COMPARED` |
| Stylist chat | `stylist_conversations` / `stylist_messages` (deterministic seed UUIDs) |
| Community | `community_posts` (deterministic seed UUIDs; natural share codes) |
| Traffic (`/admin/traffic`) | `site_visits` (sticky `visitor_id` pool → returning visitors) |
| Growth DAU/WAU/MAU | `user_activity_days` (synced with traffic through “today”) |
| Growth registrations | `user_accounts.created_at` (+ soft recent-signup cohort) |
| Growth try-on line | `TRY_ON_STARTED` daily quotas correlated with DAU |

> Older `seed-demo-world.py` wrote `demo.try_on` events, which **do not** increment overview AI counters. Prefer this script for overview, or re-apply an updated demo world. This script also **rebuilds** `site_visits` and recent `user_activity_days` so traffic/growth charts do not cliff after the last demo-world apply.

## Partner bias (4 Plus shops)

Detected by brand **name** at generate time (`XIII…` / `HOWS` / `Mental Lab` / `GODMOTHER`), not hardcoded UUIDs.

| Knob | Approx. value |
|------|----------------|
| Partner share of product-linked events | **~70%** (target band 60–75%) |
| Within partner picks | HOWS ~38% · XIII ~27% · Mental Lab ~22% · GODMOTHER ~13% |
| Remaining activity | Other approved brands (Regods, Teelab, …) |
| Pending moderation | Synthetic *non-partner* brands only |

Prod catalog reference (typical): HOWS ≈ 318, Mental Lab ≈ 35, XIII ≈ 33, GODMOTHER ≈ 10.

## Scripts

- [`deploy/oracle/scripts/seed-overview-activity.py`](../deploy/oracle/scripts/seed-overview-activity.py) — generates idempotent SQL (tag `overview-activity`)
- [`deploy/oracle/scripts/apply-overview-activity.sh`](../deploy/oracle/scripts/apply-overview-activity.sh) — export users/products → generate → `psql`

Products CSV columns: `id|brand_id|brand_name|name|image_url|purchase_url`

## Apply on Oracle VM

```bash
cd /opt/fitme
git fetch origin main && git pull --ff-only origin main
chmod +x deploy/oracle/scripts/apply-overview-activity.sh
./deploy/oracle/scripts/apply-overview-activity.sh
```

Re-run is safe: it deletes only the overview-activity cohort, then re-inserts. Markers stay **out of user-visible names/emails/captions**:

- Brands: `catalog_key = seed:overview-activity:<slug>` (+ fixed UUIDs)
- Analytics / buy clicks: `metadata.seed` / `source_page` hash fragment
- Gallery / previews / community images: `#seed=overview-activity` URL fragment
- Stylist / community rows: deterministic UUIDs
- Legacy cleanup still matches old `[overview-activity]` name/title tags, `SEED_OVERVIEW`, and `oa*` share codes

Live catalog and demo-world rows outside that cohort are kept.

Pending brands use realistic Vietnamese fashion names/emails (e.g. `Lane Atelier` / `hello@laneatelier.vn`) — never `example.vn` or `[overview-activity]` in the display name.

## Design targets (approx., with noise)

Given ~145–165 users / ~140+ active:

- Product views ≈ 287
- Consultations ≈ 110 (mid 90–130)
- Try-on started ≈ 110–125 (~3–6/day over 30d, tracks DAU without 1:1)
- Try-on generated ≈ 89% of started (not 100%)
- Buy clicks ≈ 41 (analytics + `buy_click_events`, some confirmed / leads)
- Gallery ≈ 45–50 photos, ~30+ users, last-7d &lt; total
- Outfit likes / dislikes ≈ 43 / 14
- Size / color compares ≈ 19 / 23
- Stylist conversations ≈ 27 (copy mentions XIII / Hows)
- Seed community posts ≈ 16 (natural share codes; wiped via fixed UUIDs)
- Pending moderation: ~3 brands, ~14 products (synthetic; live catalog unchanged)
- Traffic: ~30–75 visitors/day after ramp (Fri soft peak, weekend dip, day-to-day roughness, no cliff through today)
- New visitors (“khách mới”): modulated across the window — occasional 0-new days OK, but never a long recent drought (mint sticky `visitor-extra` IDs when the pool is exhausted instead of backfilling with only returning)
- Returning visitors (30d, ≥2 days): roughly **20–50%** (daily returning mix ~18–40%; sticky visitor pool + extras when exhausted)
- DAU roughly **20–55**; WAU/MAU coherent with sticky actives
- Soft recent signups: ~18 accounts (fixed UUIDs) filling the last ~2 weeks

No secrets are required; script reuses existing consumer IDs and product image URLs. Soft signups copy an existing USER `password_hash`.
