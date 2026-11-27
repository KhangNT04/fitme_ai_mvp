# Admin System Overview activity seed

Fills **Sức khỏe nền tảng** (AI consultations / AI try-on) and **Thư viện ảnh phối đồ** so the live admin dashboard reflects plausible usage.

## How metrics are computed

| Dashboard card | Source |
|----------------|--------|
| Tư vấn AI | `analytics_events.event_type = 'RECOMMENDATION_GENERATED'` |
| Thử mặc AI | `analytics_events.event_type = 'TRY_ON_STARTED'` |
| Try-on monitoring “preview đã tạo” | `analytics_events.event_type = 'TRY_ON_GENERATED'` |
| Tổng ảnh / 7 ngày / user có ảnh | `outfit_gallery_images` (`deleted_at IS NULL`) |
| Brand / SP chờ duyệt | `brands.status = 'PENDING'`, `products.status = 'PENDING_REVIEW'` |

> Older `seed-demo-world.py` wrote `demo.try_on` events, which **do not** increment overview AI counters. Prefer this script for overview, or re-apply an updated demo world.

## Scripts

- [`deploy/oracle/scripts/seed-overview-activity.py`](../deploy/oracle/scripts/seed-overview-activity.py) — generates idempotent SQL (tag `overview-activity`)
- [`deploy/oracle/scripts/apply-overview-activity.sh`](../deploy/oracle/scripts/apply-overview-activity.sh) — export users/products → generate → `psql`

## Apply on Oracle VM

```bash
cd /opt/fitme
git fetch origin main && git pull --ff-only origin main
chmod +x deploy/oracle/scripts/apply-overview-activity.sh
./deploy/oracle/scripts/apply-overview-activity.sh
```

Re-run is safe: it deletes only rows tagged `overview-activity` / `SEED_OVERVIEW` (plus leftover `demo.try_on` events), then re-inserts.

## Design targets (approx., with noise)

Given ~145 users / ~140 active:

- Consultations ≈ 110 (mid 90–130)
- Try-on started ≈ 50–60 (~35% conversion feel)
- Try-on generated ≈ 89% of started (not 100%)
- Gallery ≈ 45–50 photos, ~30+ users, last-7d &lt; total
- Pending moderation: ~3 brands, ~14 products (synthetic; live catalog unchanged)

No secrets are required; script reuses existing consumer IDs and product image URLs.
