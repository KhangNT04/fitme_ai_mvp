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

echo "==> export active products with images"
"${COMPOSE[@]}" exec -T postgres psql -U fitme -d fitme -At -F'|' -c "
SELECT p.id,
       p.brand_id,
       replace(coalesce(p.name,''), '|', ' '),
       coalesce((
         SELECT i.image_url FROM product_images i
         WHERE i.product_id = p.id
         ORDER BY i.sort_order ASC
         LIMIT 1
       ), '')
FROM products p
WHERE p.status = 'ACTIVE'
ORDER BY p.created_at DESC;
" > /tmp/overview-products.csv

prod_n=$(wc -l < /tmp/overview-products.csv | tr -d ' ')
echo "    products=$prod_n"
if [[ "$prod_n" -lt 20 ]]; then
  echo "ERROR: not enough active products" >&2
  exit 1
fi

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
  (SELECT COUNT(*) FROM brands) AS brands,
  (SELECT COUNT(*) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_total,
  (SELECT COUNT(*) FROM outfit_gallery_images
     WHERE deleted_at IS NULL AND created_at >= NOW() - INTERVAL '7 days') AS gallery_7d,
  (SELECT COUNT(DISTINCT user_id) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_users;
"

echo "==> done"
