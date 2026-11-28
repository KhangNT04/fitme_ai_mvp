#!/usr/bin/env bash
# Seed admin System Overview AI + gallery counters on Oracle Postgres.
# Idempotent: re-running replaces the overview-activity cohort only.
#
#   ./deploy/oracle/scripts/apply-overview-activity.sh
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$REPO_ROOT"

ENV_FILE=".env.oracle"
COMPOSE=(docker compose -f docker-compose.oracle.yml --env-file "$ENV_FILE")

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: $ENV_FILE missing" >&2
  exit 1
fi

echo "==> export consumer users"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -At -F'|' -c "
SELECT id, created_at::date
FROM user_accounts
WHERE role = 'USER' AND status = 'ACTIVE'
ORDER BY created_at;
" > /tmp/overview-users.csv

user_n=$(wc -l < /tmp/overview-users.csv | tr -d ' ')
echo "    users=$user_n"
if [[ "$user_n" -lt 20 ]]; then
  echo "ERROR: not enough users" >&2
  exit 1
fi

echo "==> export active products with brand + purchase URL"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -At -F'|' -c "
SELECT p.id,
       p.brand_id,
       replace(coalesce(b.name,''), '|', ' '),
       replace(coalesce(p.name,''), '|', ' '),
       coalesce((
         SELECT i.image_url FROM product_images i
         WHERE i.product_id = p.id
         ORDER BY i.sort_order ASC
         LIMIT 1
       ), ''),
       coalesce(nullif(p.purchase_url,''), 'https://example.vn/p/' || left(p.id::text, 8))
FROM products p
JOIN brands b ON b.id = p.brand_id
WHERE p.status = 'ACTIVE'
ORDER BY p.created_at DESC;
" > /tmp/overview-products.csv

prod_n=$(wc -l < /tmp/overview-products.csv | tr -d ' ')
echo "    products=$prod_n"
if [[ "$prod_n" -lt 20 ]]; then
  echo "ERROR: not enough active products" >&2
  exit 1
fi
partner_n=$("${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -At -c "
SELECT COUNT(*) FROM products p
JOIN brands b ON b.id = p.brand_id
WHERE p.status='ACTIVE'
  AND (b.name ILIKE '%XIII%' OR b.name ILIKE 'HOWS%' OR b.name ILIKE '%Hows%');
" | tr -d '[:space:]')
echo "    partner_skus=$partner_n"

echo "==> generate SQL"
python3 deploy/oracle/scripts/seed-overview-activity.py \
  /tmp/overview-users.csv /tmp/overview-products.csv > /tmp/overview-activity.sql
echo "    sql_bytes=$(wc -c < /tmp/overview-activity.sql | tr -d ' ')"

echo "==> apply"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -v ON_ERROR_STOP=1 < /tmp/overview-activity.sql | tail -30

echo "==> dashboard snapshot"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
SELECT
  (SELECT COUNT(*) FROM brands WHERE status='PENDING') AS pending_brands,
  (SELECT COUNT(*) FROM products WHERE status='PENDING_REVIEW') AS pending_products,
  (SELECT COUNT(*) FROM flagged_links WHERE status='OPEN') AS flagged,
  (SELECT COUNT(*) FROM user_accounts WHERE role='USER') AS users,
  (SELECT COUNT(DISTINCT user_id) FROM user_activity_days WHERE activity_date >= CURRENT_DATE - 30) AS active_30d,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='RECOMMENDATION_GENERATED') AS consultations,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_STARTED') AS try_ons,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='PRODUCT_VIEWED') AS views,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='BUY_CLICKED') AS buy_clicks,
  (SELECT COUNT(*) FROM brands) AS brands,
  (SELECT COUNT(*) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_total,
  (SELECT COUNT(*) FROM outfit_gallery_images
     WHERE deleted_at IS NULL AND created_at >= NOW() - INTERVAL '7 days') AS gallery_7d,
  (SELECT COUNT(DISTINCT user_id) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_users,
  (SELECT COUNT(*) FROM brands WHERE catalog_key LIKE 'seed:overview-activity%') AS seed_pending_brands,
  (SELECT COUNT(*) FROM stylist_conversations) AS stylist_total,
  (SELECT name || ' <' || contact_email || '>' FROM brands
     WHERE catalog_key LIKE 'seed:overview-activity%' ORDER BY name LIMIT 1) AS sample_pending;
"

echo "==> partner share (XIII + HOWS) on seeded events"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
WITH partners AS (
  SELECT id FROM brands
  WHERE name ILIKE '%XIII%' OR name ILIKE 'HOWS%' OR name ILIKE '%Hows%'
)
SELECT e.event_type,
       COUNT(*) FILTER (WHERE e.brand_id IN (SELECT id FROM partners)) AS partner,
       COUNT(*) AS total,
       ROUND(100.0 * COUNT(*) FILTER (WHERE e.brand_id IN (SELECT id FROM partners))
             / NULLIF(COUNT(*),0), 1) AS partner_pct
FROM analytics_events e
WHERE e.metadata->>'seed' = 'overview-activity'
  AND e.event_type IN (
    'RECOMMENDATION_GENERATED','TRY_ON_STARTED','TRY_ON_GENERATED',
    'PRODUCT_VIEWED','BUY_CLICKED','OUTFIT_LIKED'
  )
GROUP BY e.event_type
ORDER BY e.event_type;
"

echo "==> brand portal snapshot (XIII / HOWS)"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
SELECT b.name,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='PRODUCT_VIEWED') AS views,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='RECOMMENDATION_GENERATED') AS rec,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='TRY_ON_STARTED') AS try_s,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='TRY_ON_GENERATED') AS try_g,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='BUY_CLICKED') AS buy,
  (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id=b.id AND e.event_type='OUTFIT_LIKED') AS likes,
  (SELECT COUNT(*) FROM brand_leads l WHERE l.brand_id=b.id) AS leads
FROM brands b
WHERE b.name ILIKE '%XIII%' OR b.name ILIKE 'HOWS%' OR b.name ILIKE '%Hows%'
ORDER BY b.name;
"

echo "==> traffic + growth (last 14 days)"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
SELECT v.visit_date,
       v.visitors,
       v.views,
       v.new_visitors,
       COALESCE(a.active, 0) AS dau,
       COALESCE(t.try_ons, 0) AS try_ons,
       COALESCE(s.signups, 0) AS signups
FROM (
  SELECT sv.visit_date,
         COUNT(*) AS visitors,
         SUM(sv.page_views) AS views,
         COUNT(*) FILTER (WHERE f.first_date = sv.visit_date) AS new_visitors
  FROM site_visits sv
  JOIN (
    SELECT visitor_id, MIN(visit_date) AS first_date
    FROM site_visits
    GROUP BY visitor_id
  ) f ON f.visitor_id = sv.visitor_id
  WHERE sv.visit_date >= CURRENT_DATE - 13
  GROUP BY 1
) v
LEFT JOIN (
  SELECT activity_date, COUNT(*) AS active
  FROM user_activity_days
  WHERE activity_date >= CURRENT_DATE - 13
  GROUP BY 1
) a ON a.activity_date = v.visit_date
LEFT JOIN (
  SELECT (created_at AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS d,
         COUNT(*) AS try_ons
  FROM analytics_events
  WHERE event_type = 'TRY_ON_STARTED'
    AND created_at >= NOW() - INTERVAL '16 days'
  GROUP BY 1
) t ON t.d = v.visit_date
LEFT JOIN (
  SELECT (created_at AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS d,
         COUNT(*) AS signups
  FROM user_accounts
  WHERE role = 'USER' AND created_at >= NOW() - INTERVAL '16 days'
  GROUP BY 1
) s ON s.d = v.visit_date
ORDER BY 1;
"

echo "==> traffic health"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
SELECT
  (SELECT COUNT(*) FROM site_visits WHERE visit_date = CURRENT_DATE) AS visits_today,
  (SELECT COUNT(*) FROM user_activity_days WHERE activity_date = CURRENT_DATE) AS dau_today,
  (SELECT COUNT(DISTINCT user_id) FROM user_activity_days WHERE activity_date >= CURRENT_DATE - 6) AS wau,
  (SELECT COUNT(DISTINCT user_id) FROM user_activity_days WHERE activity_date >= CURRENT_DATE - 29) AS mau,
  (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE days >= 2) / NULLIF(COUNT(*),0), 1)
     FROM (SELECT visitor_id, COUNT(*) AS days FROM site_visits
           WHERE visit_date >= CURRENT_DATE - 29 GROUP BY visitor_id) x) AS return_pct_30d,
  (SELECT name || ' <' || contact_email || '>' FROM brands
     WHERE catalog_key LIKE 'seed:overview-activity%' ORDER BY name LIMIT 1) AS sample_pending;
"

echo "==> active users × try-on coherence (power vs light)"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -c "
WITH act AS (
  SELECT a.user_id,
         COUNT(*) FILTER (WHERE a.activity_date >= CURRENT_DATE - 6) AS days_7d,
         COUNT(*) FILTER (WHERE a.activity_date >= CURRENT_DATE - 29) AS days_30d
  FROM user_activity_days a
  JOIN user_accounts u ON u.id = a.user_id AND u.role = 'USER'
  GROUP BY a.user_id
),
eng AS (
  SELECT user_id,
         COUNT(*) FILTER (WHERE event_type = 'PRODUCT_VIEWED') AS views,
         COUNT(*) FILTER (WHERE event_type = 'RECOMMENDATION_GENERATED') AS recs,
         COUNT(*) FILTER (WHERE event_type = 'TRY_ON_STARTED') AS try_s
  FROM analytics_events
  WHERE user_id IS NOT NULL
  GROUP BY user_id
),
j AS (
  SELECT a.*, COALESCE(e.views,0) AS views, COALESCE(e.recs,0) AS recs, COALESCE(e.try_s,0) AS try_s
  FROM act a LEFT JOIN eng e ON e.user_id = a.user_id
)
SELECT
  COUNT(*) FILTER (WHERE days_7d >= 3) AS wau_heavy,
  COUNT(*) FILTER (WHERE days_7d >= 3 AND try_s = 0) AS heavy_no_tryon,
  COUNT(*) FILTER (WHERE days_7d >= 3 AND views = 0 AND recs = 0 AND try_s = 0) AS heavy_zero_eng,
  ROUND(100.0 * COUNT(*) FILTER (WHERE days_7d >= 1 AND try_s > 0)
        / NULLIF(COUNT(*) FILTER (WHERE days_7d >= 1),0), 1) AS wau_tryon_share_pct,
  ROUND(AVG(try_s) FILTER (WHERE days_7d >= 3), 2) AS avg_try_heavy,
  ROUND(AVG(try_s) FILTER (WHERE days_7d = 1), 2) AS avg_try_light
FROM j;
"

echo "==> done"
