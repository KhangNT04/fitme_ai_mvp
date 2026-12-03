#!/usr/bin/env python3
"""Seed Platform Health + Outfit Photo Library + brand-portal engagement for admin System Overview.

Dashboard wiring (AnalyticsService / GalleryService / BrandCustomerMetricsService / SiteTraffic):
  - Tư vấn AI     = analytics_events WHERE event_type = 'RECOMMENDATION_GENERATED'
  - Thử mặc AI    = analytics_events WHERE event_type = 'TRY_ON_STARTED'
  - Try-on success feel also needs TRY_ON_GENERATED (+ some FAILED preview_generations)
  - Thư viện ảnh  = outfit_gallery_images (deleted_at IS NULL)
  - Brand portal  = PRODUCT_VIEWED, BUY_CLICKED, OUTFIT_LIKED/DISLIKED, SIZE/COLOR_COMPARED,
                    buy_click_events + brand_leads, TRY_ON_GENERATED metadata brandIds
  - Traffic page  = site_visits (sticky visitor_ids → returning visitors > 0)
  - Growth page   = user_activity_days (DAU/WAU/MAU) + user_accounts.created_at + TRY_ON_STARTED

Partner bias: ~60–75% of engagement attaches to the 4 Plus partners (XIII Elements, HOWS,
Mental Lab, GODMOTHER — detected by brand name). Within that bucket HOWS/XIII stay heavier;
Mental Lab / GODMOTHER get a fair share so Plus dashboards look alive. Remaining activity
spreads across other approved brands. Pending moderation stays on synthetic non-partner brands.

Also rebuilds traffic + daily activity through “today” (Asia/Ho_Chi_Minh) so admin charts do
not cliff to zero after the last demo-world apply. Soft recent signups fill registration gaps.

Engagement is activity-weighted: sticky DAU/WAU users get a denser views → consult → try-on →
gallery/buy funnel; quiet actives stay sparse. Same apply re-syncs analytics, try-ons, gallery,
activity days, site_visits, brand leads, stylist, and community so Overview/Traffic/Growth stay
coherent (no “online nhiều mà không làm gì”).

Usage on the VM (or locally with exported CSVs):
  # users: id|created_at
  # products: id|brand_id|brand_name|name|image_url|purchase_url
  python3 deploy/oracle/scripts/seed-overview-activity.py \\
      /tmp/overview-users.csv /tmp/overview-products.csv > /tmp/overview-activity.sql

Or: ./deploy/oracle/scripts/apply-overview-activity.sh
"""
from __future__ import annotations

import csv
import json
import random
import sys
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:
    TZ = timezone(timedelta(hours=7))

SEED = 20261128
rng = random.Random(SEED)
TODAY = date.today()
SEED_TAG = "overview-activity"
# Internal-only markers (never put SEED_TAG in user-visible name/title/caption/email).
CATALOG_KEY = f"seed:{SEED_TAG}"
SOURCE_PAGE = f"/discover#{SEED_TAG}"
SEED_NS = uuid.uuid5(uuid.NAMESPACE_DNS, f"fitme.{SEED_TAG}")
SHARE_CODE_ALPHABET = "abcdefghijkmnopqrstuvwxyz23456789"

# Traffic / growth series (matches historical demo-world ramp, continues through TODAY).
TRAFFIC_START = date(2026, 9, 15)
# Sticky pool for returning visitors; overflow days mint deterministic visitor-extra UUIDs
# so “khách mới” never cliffs when the pool is exhausted.
VISITOR_POOL = 1600
RECENT_SIGNUP_USERS = 18
# Cap consecutive zero-new days so charts never show a long recent acquisition drought.
MAX_ZERO_NEW_STREAK = 2

# Approximate targets given ~145–165 users / ~140+ active (with market noise).
# Consultations + try-ons sit above 300; views/downstream funnel scale so Overview stays coherent.
TARGET_VIEWS = 780
TARGET_REC_EVENTS = 320
TARGET_TRY_STARTED = 320  # ~10–12/day over 30d; correlates with DAU, not 1:1
TRY_SUCCESS_RATE = 0.89
TARGET_GALLERY = 95
TARGET_GALLERY_USERS = 55
TARGET_GALLERY_LAST7 = 22
TARGET_BUY_CLICKS = 95
TARGET_LIKES = 100
TARGET_DISLIKES = 32
TARGET_SIZE_COMPARE = 45
TARGET_COLOR_COMPARE = 52
TARGET_STYLIST = 48
TARGET_COMMUNITY_POSTS = 28
PENDING_PRODUCTS = 14

# Partner share of product-linked activity (within 60–75%).
PARTNER_SHARE = 0.70
# Within partner picks (sums to 1.0): HOWS largest catalog, XIII streetwear hero,
# Mental Lab / GODMOTHER newer Plus shops — imperfect on purpose.
PARTNER_PICK_WEIGHTS = {
    "hows": 0.38,
    "xiii": 0.27,
    "mental": 0.22,
    "godmother": 0.13,
}

FIRST_NAMES = [
    "An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Hải", "Hùng", "Hương", "Khánh",
    "Lan", "Linh", "Minh", "Nam", "Ngọc", "Phúc", "Quân", "Sơn", "Trang", "Tuấn",
    "Uyên", "Vân", "Vy", "Yến", "Đức", "Thảo", "Nhung", "Khoa", "My", "Phương",
]
LAST_NAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng",
    "Bùi", "Đỗ", "Hồ", "Ngô", "Dương",
]
EMAIL_DOMAINS = (
    ["gmail.com"] * 55
    + ["yahoo.com"] * 12
    + ["outlook.com"] * 8
    + ["hotmail.com"] * 6
    + ["icloud.com"] * 5
    + ["mail.com"] * 3
    + ["ueh.edu.vn"] * 2
    + ["student.ctu.edu.vn"] * 2
)

# Synthetic pending brands — production-real display fields; idempotent via catalog_key + fixed UUIDs.
PENDING_BRAND_DEFS = [
    {
        "key": "lane-atelier",
        "name": "Lane Atelier",
        "description": (
            "Thương hiệu thời trang tối giản tại TP.HCM — linen, cotton dày và form "
            "công sở nhẹ cho nữ văn phòng 25–35."
        ),
        "email": "hello@laneatelier.vn",
        "phone": "02873001248",
        "website": "https://laneatelier.vn",
        "instagram": "https://instagram.com/laneatelier.vn",
    },
    {
        "key": "pho-cotton",
        "name": "Phố Cotton",
        "description": (
            "Local brand áo thun & denim streetwear từ Đà Nẵng. Cotton 220gsm, "
            "in DTG, giao hàng toàn quốc."
        ),
        "email": "lienhe@phocotton.com",
        "phone": "02363771209",
        "website": "https://phocotton.com",
        "instagram": "https://instagram.com/phocotton.dn",
    },
    {
        "key": "may-softwear",
        "name": "Mây Softwear",
        "description": (
            "Đồ mặc nhà và athleisure nữ — vải modal/spandex mềm, thiết kế tại Hà Nội, "
            "tập trung fit thoải mái cả ngày."
        ),
        "email": "studio@maysoftwear.vn",
        "phone": "02473009831",
        "website": "https://maysoftwear.vn",
        "instagram": "https://instagram.com/maysoftwear",
    },
]


def seed_uuid(kind: str, index: int | str = 0) -> str:
    """Deterministic UUID for idempotent wipe/re-insert without visible name tags."""
    return str(uuid.uuid5(SEED_NS, f"{kind}:{index}"))


def seed_share_code(index: int) -> str:
    """Natural-looking 10-char share code (same alphabet as CommunityService)."""
    local = random.Random(SEED ^ (index * 0x9E3779B9))
    return "".join(local.choice(SHARE_CODE_ALPHABET) for _ in range(10))


@dataclass
class User:
    id: str
    created: date


@dataclass
class Product:
    id: str
    brand_id: str
    brand_name: str
    name: str
    image_url: str
    purchase_url: str
    partner: str | None  # "xiii" | "hows" | "mental" | "godmother" | None


def sql_str(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def sql_uuid(value: str | None) -> str:
    if not value:
        return "NULL"
    return f"'{value}'::uuid"


def ts(day: date, hour: int | None = None, minute: int | None = None) -> str:
    h = hour if hour is not None else rng.randint(8, 21)
    m = minute if minute is not None else rng.randint(0, 59)
    if day.weekday() >= 5 and hour is None:
        h = rng.randint(10, 22)
    dt = datetime(day.year, day.month, day.day, h, m, rng.randint(0, 59), tzinfo=TZ)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def jitter_day(user: User, within_days: int = 30) -> date:
    earliest = max(user.created, TODAY - timedelta(days=within_days))
    span = max(0, (TODAY - earliest).days)
    if span == 0:
        return TODAY
    for _ in range(8):
        d = earliest + timedelta(days=rng.randint(0, span))
        if d.weekday() < 5 or rng.random() < 0.38:
            return d
    return earliest + timedelta(days=rng.randint(0, span))


def ascii_slug(value: str) -> str:
    table = str.maketrans(
        "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
        "ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ",
        "aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd"
        "AAAAAAAAAAAAAAAAAEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYYD",
    )
    return value.translate(table).lower()


def visitors_for(day: date) -> int:
    """Messy ~30–75 visitors/day after ramp; weekends softer; Friday/promo peaks; real roughness."""
    days = (day - TRAFFIC_START).days
    if days < 0:
        return 0
    if days < 20:
        base = 8 + days * 1.25
    elif days < 40:
        base = 33 + (days - 20) * 0.75
    else:
        base = 48
    # Mild seasonal drift so the last week is not a flat copy of prior weeks.
    base += 3.5 * ((days % 13) - 6) / 6.0
    noise = rng.gauss(0, 11.0)
    # Occasional soft spikes / dips (campaign, rain day, holiday-adjacent).
    if rng.random() < 0.10:
        noise += rng.choice([-1, 1]) * rng.uniform(14, 26)
    elif rng.random() < 0.08:
        noise -= rng.uniform(8, 16)
    weekend = -12 if day.weekday() == 6 else (-8 if day.weekday() == 5 else 0)
    friday = 11 if day.weekday() == 4 else 0
    promo = 16 if rng.random() < 0.08 else (-11 if rng.random() < 0.06 else 0)
    # Soft mid-month trough / late-month rebound without going to zero.
    if day.day in (21, 22) and day.month == 11 and day.year == 2026:
        base *= 0.78
    floor = 14 if days >= 40 else 5
    return max(floor, min(92, int(round(base + noise + weekend + friday + promo))))


def dau_for(day: date, visitors: int) -> int:
    """Active consumers for the day — correlated with traffic, typically ~45–85% of visitors."""
    ratio = rng.uniform(0.48, 0.82)
    if day.weekday() >= 5:
        ratio *= 0.88
    if day.weekday() == 4:
        ratio *= 1.06
    target = int(round(visitors * ratio))
    lo, hi = (14, 58) if (day - TRAFFIC_START).days >= 40 else (6, 45)
    return max(lo, min(hi, target, visitors + 4))


def tryons_for_day(dau: int) -> int:
    """Try-ons correlate with DAU without tracking 1:1 (~12–22% of active users)."""
    if dau <= 0:
        return 0
    rate = rng.uniform(0.11, 0.23)
    if rng.random() < 0.12:
        rate += 0.06
    return max(0, int(round(dau * rate + rng.gauss(0, 0.8))))


def pick_weighted_day(user: User, weights: dict[date, float]) -> date:
    eligible = {d: w for d, w in weights.items() if d >= user.created and w > 0}
    if not eligible:
        return max(user.created, TODAY)
    days = list(eligible.keys())
    ws = [eligible[d] for d in days]
    return rng.choices(days, weights=ws, k=1)[0]


def engagement_weight(days_7d: int, days_30d: int) -> float:
    """Sampling weight so sticky WAU/DAU users dominate product funnels."""
    return 0.20 + days_7d * 2.4 + days_30d * 0.55


def classify_partner(brand_name: str) -> str | None:
    n = (brand_name or "").strip().lower()
    if "xiii" in n or "13 elements" in n or "xiiielements" in n:
        return "xiii"
    if n == "hows" or n.startswith("hows ") or "hows®" in n or n == "hows.":
        return "hows"
    if "mental" in n:
        return "mental"
    if "godmother" in n:
        return "godmother"
    return None


def load_users(path: Path) -> list[User]:
    rows: list[User] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 2:
                continue
            uid = parts[0].strip()
            raw = parts[1].strip()[:10]
            try:
                created = date.fromisoformat(raw)
            except ValueError:
                created = TODAY - timedelta(days=rng.randint(5, 40))
            rows.append(User(id=uid, created=created))
    if not rows:
        raise SystemExit("no users loaded")
    return rows


def load_products(path: Path) -> list[Product]:
    """Accepts legacy 4-col or extended 6-col exports."""
    rows: list[Product] = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="|")
        for parts in reader:
            if len(parts) < 4:
                continue
            if len(parts) >= 6:
                brand_id, brand_name, name, image, purchase = (
                    parts[1].strip(),
                    parts[2].strip(),
                    parts[3].strip(),
                    parts[4].strip(),
                    parts[5].strip(),
                )
            else:
                brand_id, brand_name, name, image = (
                    parts[1].strip(),
                    "",
                    parts[2].strip(),
                    parts[3].strip(),
                )
                purchase = ""
            if not image.startswith("http"):
                continue
            if not purchase.startswith("http"):
                purchase = f"https://example.vn/p/{parts[0].strip()[:8]}"
            rows.append(
                Product(
                    id=parts[0].strip(),
                    brand_id=brand_id,
                    brand_name=brand_name,
                    name=name,
                    image_url=image,
                    purchase_url=purchase,
                    partner=classify_partner(brand_name),
                )
            )
    if len(rows) < 10:
        raise SystemExit("need ≥10 products with image URLs")
    return rows


def emit(sql: str) -> None:
    print(sql.rstrip() + ("" if sql.rstrip().endswith(";") else ";"))


def meta(extra: dict | None = None) -> str:
    payload: dict = {"seed": SEED_TAG}
    if extra:
        payload.update(extra)
    return sql_str(json.dumps(payload, ensure_ascii=False))


def pick_product(
    pools: dict[str, list[Product]],
    other: list[Product],
    all_products: list[Product],
) -> Product:
    """Weighted pick: ~PARTNER_SHARE across 4 Plus partners, else other brands."""
    live = {k: v for k, v in pools.items() if v}
    partner_pool_ok = bool(live)
    other_ok = bool(other)
    roll = rng.random()
    if partner_pool_ok and (not other_ok or roll < PARTNER_SHARE):
        keys = list(live.keys())
        weights = [PARTNER_PICK_WEIGHTS.get(k, 0.1) for k in keys]
        key = rng.choices(keys, weights=weights, k=1)[0]
        return rng.choice(live[key])
    if other_ok:
        return rng.choice(other)
    return rng.choice(all_products)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: seed-overview-activity.py users.csv products.csv\n"
            "  users: id|created_at\n"
            "  products: id|brand_id|brand_name|name|image_url|purchase_url"
        )

    users = load_users(Path(sys.argv[1]))
    products = load_products(Path(sys.argv[2]))

    stylist_ids_sql = ", ".join(f"'{seed_uuid('stylist', i)}'::uuid" for i in range(TARGET_STYLIST))
    community_ids_sql = ", ".join(
        f"'{seed_uuid('community', i)}'::uuid" for i in range(TARGET_COMMUNITY_POSTS)
    )
    pending_brand_ids = [seed_uuid("brand", b["key"]) for b in PENDING_BRAND_DEFS]
    pending_brand_ids_sql = ", ".join(f"'{bid}'::uuid" for bid in pending_brand_ids)
    recent_user_ids = [seed_uuid("user", i) for i in range(RECENT_SIGNUP_USERS)]
    recent_user_ids_sql = ", ".join(f"'{uid}'::uuid" for uid in recent_user_ids)
    recent_id_set = set(recent_user_ids)
    # Drop prior soft-signup cohort from the CSV export; they are wiped + re-inserted below.
    users = [u for u in users if u.id not in recent_id_set]
    rng.shuffle(users)

    partner_pools = {
        "xiii": [p for p in products if p.partner == "xiii"],
        "hows": [p for p in products if p.partner == "hows"],
        "mental": [p for p in products if p.partner == "mental"],
        "godmother": [p for p in products if p.partner == "godmother"],
    }
    xiii = partner_pools["xiii"]
    hows = partner_pools["hows"]
    other = [p for p in products if p.partner is None]
    partner_brand_ids = {p.brand_id for ps in partner_pools.values() for p in ps}

    emit("-- FitMe admin overview activity seed (idempotent, partner-biased)")
    emit(f"-- seed={SEED} tag={SEED_TAG} generated={datetime.now(timezone.utc).isoformat()}")
    emit(
        f"-- partners: xiii={len(xiii)} hows={len(hows)} mental={len(partner_pools['mental'])} "
        f"godmother={len(partner_pools['godmother'])} other={len(other)} "
        f"target_partner_share={PARTNER_SHARE}"
    )
    emit(
        f"-- traffic_start={TRAFFIC_START.isoformat()} today={TODAY.isoformat()} "
        f"recent_signups={RECENT_SIGNUP_USERS} try_started_target={TARGET_TRY_STARTED}"
    )
    if not any(partner_pools.values()):
        emit("-- WARNING: no Plus partner products detected by brand_name; falling back to uniform picks")
    emit("BEGIN;")

    # --- wipe previous overview-activity cohort only
    # Markers: catalog_key, metadata.seed, source_page hash, #seed= URL fragment,
    # deterministic UUIDs. Also wipe legacy name/title/caption/[tag] and oa* share codes.
    emit(
        f"""
DELETE FROM community_post_likes
WHERE post_id IN (
  SELECT id FROM community_posts
  WHERE id IN ({community_ids_sql})
     OR share_code LIKE 'oa%'
     OR title LIKE '%[{SEED_TAG}]%'
     OR caption LIKE '%[{SEED_TAG}]%'
     OR image_url LIKE '%#seed={SEED_TAG}%'
);
DELETE FROM community_post_saves
WHERE post_id IN (
  SELECT id FROM community_posts
  WHERE id IN ({community_ids_sql})
     OR share_code LIKE 'oa%'
     OR title LIKE '%[{SEED_TAG}]%'
     OR caption LIKE '%[{SEED_TAG}]%'
     OR image_url LIKE '%#seed={SEED_TAG}%'
);
DELETE FROM community_comments
WHERE post_id IN (
  SELECT id FROM community_posts
  WHERE id IN ({community_ids_sql})
     OR share_code LIKE 'oa%'
     OR title LIKE '%[{SEED_TAG}]%'
     OR caption LIKE '%[{SEED_TAG}]%'
     OR image_url LIKE '%#seed={SEED_TAG}%'
);
DELETE FROM community_posts
WHERE id IN ({community_ids_sql})
   OR share_code LIKE 'oa%'
   OR title LIKE '%[{SEED_TAG}]%'
   OR caption LIKE '%[{SEED_TAG}]%'
   OR image_url LIKE '%#seed={SEED_TAG}%';

DELETE FROM stylist_messages
WHERE conversation_id IN ({stylist_ids_sql})
   OR conversation_id IN (
        SELECT id FROM stylist_conversations WHERE title LIKE '%[{SEED_TAG}]%'
   );
DELETE FROM stylist_conversations
WHERE id IN ({stylist_ids_sql})
   OR title LIKE '%[{SEED_TAG}]%';

DELETE FROM brand_leads
WHERE buy_click_event_id IN (
  SELECT id FROM buy_click_events WHERE source_page LIKE '%{SEED_TAG}%'
);
DELETE FROM buy_click_events WHERE source_page LIKE '%{SEED_TAG}%';

DELETE FROM outfit_gallery_images
WHERE preview_source = 'SEED_OVERVIEW'
   OR image_url LIKE '%#seed={SEED_TAG}%';

-- Capture seed-linked IDs before clearing analytics (FK parent deletes need this)
CREATE TEMP TABLE _oa_recs ON COMMIT DROP AS
SELECT recommendation_id AS id FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}' AND recommendation_id IS NOT NULL
UNION
SELECT id FROM recommendations WHERE title LIKE '%[{SEED_TAG}]%';

CREATE TEMP TABLE _oa_tryons ON COMMIT DROP AS
SELECT try_on_request_id AS id FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}' AND try_on_request_id IS NOT NULL
UNION
SELECT id FROM try_on_requests WHERE occasion = '[{SEED_TAG}]'
UNION
SELECT try_on_request_id FROM preview_generations
WHERE preview_image_url LIKE '%#seed={SEED_TAG}%'
   OR error_message LIKE '%[{SEED_TAG}]%';

DELETE FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}'
   OR event_type = 'demo.try_on'
   OR recommendation_id IN (SELECT id FROM _oa_recs)
   OR try_on_request_id IN (SELECT id FROM _oa_tryons);

DELETE FROM recommendation_items WHERE recommendation_id IN (SELECT id FROM _oa_recs);
DELETE FROM recommendations WHERE id IN (SELECT id FROM _oa_recs);

UPDATE try_on_requests
SET preview_generation_id = NULL
WHERE id IN (SELECT id FROM _oa_tryons)
   OR preview_generation_id IN (
        SELECT id FROM preview_generations
        WHERE error_message LIKE '%[{SEED_TAG}]%'
           OR preview_image_url LIKE '%#seed={SEED_TAG}%'
           OR try_on_request_id IN (SELECT id FROM _oa_tryons)
   );

DELETE FROM preview_generations
WHERE error_message LIKE '%[{SEED_TAG}]%'
   OR preview_image_url LIKE '%#seed={SEED_TAG}%'
   OR try_on_request_id IN (SELECT id FROM _oa_tryons);

DELETE FROM try_on_items WHERE try_on_request_id IN (SELECT id FROM _oa_tryons);
DELETE FROM try_on_requests WHERE id IN (SELECT id FROM _oa_tryons);

DELETE FROM product_images
WHERE product_id IN (
  SELECT id FROM products
  WHERE brand_id IN ({pending_brand_ids_sql})
     OR name LIKE '%[{SEED_TAG}]%'
     OR purchase_url LIKE '%#seed={SEED_TAG}%'
);
DELETE FROM products
WHERE brand_id IN ({pending_brand_ids_sql})
   OR name LIKE '%[{SEED_TAG}]%'
   OR purchase_url LIKE '%#seed={SEED_TAG}%';
DELETE FROM brands
WHERE id IN ({pending_brand_ids_sql})
   OR catalog_key = '{CATALOG_KEY}'
   OR catalog_key LIKE '{CATALOG_KEY}:%'
   OR name LIKE '%[{SEED_TAG}]%';

-- Traffic + growth series (full replace so returning-visitor math is coherent)
DELETE FROM site_visits;
DELETE FROM user_activity_days
WHERE activity_date >= '{TRAFFIC_START.isoformat()}';

-- Soft recent-signup cohort (fixed UUIDs; no seed markers in email/name)
DELETE FROM consent_records WHERE user_id IN ({recent_user_ids_sql});
DELETE FROM brand_leads WHERE user_id IN ({recent_user_ids_sql});
DELETE FROM fitken_wallets WHERE user_id IN ({recent_user_ids_sql});
DELETE FROM user_accounts WHERE id IN ({recent_user_ids_sql});
"""
    )

    # --- pending moderation queue (synthetic non-partner brands)
    for i, brand in enumerate(PENDING_BRAND_DEFS):
        bid = pending_brand_ids[i]
        created = TODAY - timedelta(days=rng.randint(1, 9))
        brand_catalog_key = f"{CATALOG_KEY}:{brand['key']}"
        emit(
            "INSERT INTO brands "
            "(id, name, description, website_url, instagram_url, contact_email, contact_phone, "
            "status, catalog_key, catalog_managed, created_at, updated_at) "
            f"VALUES ('{bid}'::uuid, {sql_str(brand['name'])}, "
            f"{sql_str(brand['description'])}, "
            f"{sql_str(brand['website'])}, {sql_str(brand['instagram'])}, "
            f"{sql_str(brand['email'])}, {sql_str(brand['phone'])}, 'PENDING', "
            f"{sql_str(brand_catalog_key)}, FALSE, "
            f"'{ts(created)}'::timestamp, '{ts(created)}'::timestamp);"
        )

    pending_product_defs = [
        ("Áo thun essentials", "Áo thun", "Cotton 220gsm, form regular, cổ tròn."),
        ("Quần jean ống rộng", "Quần jean", "Denim wash nhẹ, ống rộng, lưng cao."),
        ("Áo sơ mi linen", "Áo sơ mi", "Linen pha, tay dài, phù hợp công sở nhẹ."),
        ("Chân váy midi", "Đầm", "Váy midi chữ A, lưng thun ẩn."),
        ("Áo khoác nhẹ", "Áo khoác", "Khoác gió mỏng, túi kéo hai bên."),
        ("Quần short kaki", "Quần short", "Kaki stretch, dài trên gối."),
        ("Đầm suông cotton", "Đầm", "Đầm suông một màu, túi hộp."),
        ("Áo polo basic", "Áo thun", "Polo piqué, bo cổ dệt."),
        ("Quần Tây slim", "Quần Tây", "Quần âu slim, ly trước nhẹ."),
        ("Áo cardigan mỏng", "Áo khoác", "Cardigan len mỏng, cài khuy."),
        ("Chân váy chữ A", "Đầm", "Chân váy chữ A ngang gối, khóa sau."),
        ("Áo blouse công sở", "Áo sơ mi", "Blouse cổ V, tay lỡ, vải mềm."),
        ("Quần jogger", "Quần jogger", "Jogger nỉ cotton, bo gấu."),
        ("Áo len cổ tròn", "Áo len", "Len cotton cổ tròn, dệt gân."),
        ("Set đồ đi làm", "Set đồ", "Áo sơ mi + quần âu phối sẵn."),
        ("Áo crop denim", "Áo khoác", "Áo khoác denim crop, wash xanh nhạt."),
    ]
    brand_slug = {pending_brand_ids[i]: b["website"].rstrip("/") for i, b in enumerate(PENDING_BRAND_DEFS)}
    for i in range(PENDING_PRODUCTS):
        pid = seed_uuid("product", i)
        brand_id = pending_brand_ids[i % len(pending_brand_ids)]
        created = TODAY - timedelta(days=rng.randint(0, 6))
        price = int(
            rng.choice([159000, 189000, 229000, 279000, 319000, 349000, 399000])
            + rng.randint(-7000, 9000)
        )
        src = rng.choice(other or products)
        pname, category, pdesc = pending_product_defs[i % len(pending_product_defs)]
        slug = f"sp-{i + 1:02d}"
        purchase = f"{brand_slug[brand_id]}/san-pham/{slug}"
        emit(
            "INSERT INTO products "
            "(id, brand_id, name, description, category, price, currency, status, "
            "purchase_url, stock_status, ai_try_on_eligible, created_at, updated_at) "
            f"VALUES ('{pid}'::uuid, '{brand_id}'::uuid, "
            f"{sql_str(pname)}, "
            f"{sql_str(pdesc)}, "
            f"{sql_str(category)}, "
            f"{price}, 'VND', 'PENDING_REVIEW', "
            f"{sql_str(purchase)}, 'IN_STOCK', FALSE, "
            f"'{ts(created)}'::timestamp, '{ts(created)}'::timestamp);"
        )
        emit(
            "INSERT INTO product_images (id, product_id, image_url, image_type, sort_order) "
            f"VALUES (gen_random_uuid(), '{pid}'::uuid, {sql_str(src.image_url)}, 'MAIN', 0);"
        )

    # --- Soft recent signups (fill registration cliff; password copied from any existing USER)
    used_emails = set()
    recent_users: list[User] = []
    # Guarantee ≥1 signup on each of the last 8 days, then sprinkle the rest across ~14d.
    recent_created_days: list[date] = [TODAY - timedelta(days=back) for back in range(0, 8)]
    while len(recent_created_days) < RECENT_SIGNUP_USERS:
        back = rng.randint(0, 13)
        # Slight weekday bias (fewer Sunday signups).
        if (TODAY - timedelta(days=back)).weekday() == 6 and rng.random() < 0.45:
            continue
        recent_created_days.append(TODAY - timedelta(days=back))
    rng.shuffle(recent_created_days)
    for i, uid in enumerate(recent_user_ids):
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        f_slug, l_slug = ascii_slug(first), ascii_slug(last)
        styles = [
            f"{f_slug}.{l_slug}",
            f"{f_slug}{l_slug}",
            f"{f_slug}{rng.randint(70, 99)}",
            f"{l_slug}.{f_slug}",
            f"{f_slug[0]}.{l_slug}{rng.randint(1, 9)}",
            f"{f_slug}_{l_slug[:3]}",
        ]
        local = styles[i % len(styles)]
        local = "".join(ch for ch in local if ch.isalnum() or ch in "._")[:24]
        email = f"{local}{i:02d}@{EMAIL_DOMAINS[i % len(EMAIL_DOMAINS)]}"
        n = 0
        while email in used_emails:
            n += 1
            email = f"{local}{i:02d}{n}@{EMAIL_DOMAINS[(i + n) % len(EMAIL_DOMAINS)]}"
        used_emails.add(email)
        created = recent_created_days[i]
        recent_users.append(User(id=uid, created=created))
        display = f"{last} {first}"
        emit(
            "INSERT INTO user_accounts "
            "(id, email, password_hash, display_name, role, email_verified, status, "
            "created_at, updated_at) "
            f"SELECT '{uid}'::uuid, {sql_str(email)}, u.password_hash, {sql_str(display)}, "
            f"'USER', TRUE, 'ACTIVE', '{ts(created)}'::timestamp, '{ts(created)}'::timestamp "
            "FROM user_accounts u WHERE u.role = 'USER' AND u.password_hash IS NOT NULL "
            "ORDER BY u.created_at LIMIT 1 "
            "ON CONFLICT (id) DO NOTHING;"
        )
        emit(
            "INSERT INTO fitken_wallets (user_id, subscription_remaining, bonus_remaining, created_at, updated_at) "
            f"VALUES ('{uid}'::uuid, 0, {5 + rng.randint(0, 35)}, NOW(), NOW()) "
            "ON CONFLICT (user_id) DO NOTHING;"
        )
    users = users + recent_users
    rng.shuffle(users)

    # --- Traffic (site_visits) + daily activity (user_activity_days)
    # newVisitors (API) = visitors whose MIN(visit_date) equals that day.
    visitor_ids = [seed_uuid("visitor", i) for i in range(VISITOR_POOL)]
    visitor_first: dict[str, date] = {}
    active_by_day: dict[date, list[User]] = {}
    day_weights: dict[date, float] = {}
    visitors_by_day: dict[date, int] = {}
    zero_new_streak = 0
    extra_mint = 0

    day = TRAFFIC_START
    while day <= TODAY:
        n_visitors = visitors_for(day)
        visitors_by_day[day] = n_visitors
        returning = [v for v, first in visitor_first.items() if first < day]
        chosen: list[str] = []

        # New/returning mix varies by day. Daily returning ~18–40% keeps 30d ≥2-day
        # share roughly in the 20–50% band; mint extras when the sticky pool is empty
        # so “khách mới” never cliffs. Occasional 0-new gaps are OK, but not long droughts.
        if not returning:
            want_new = n_visitors
        elif zero_new_streak >= MAX_ZERO_NEW_STREAK:
            want_new = max(2, int(round(n_visitors * rng.uniform(0.55, 0.75))))
        elif rng.random() < 0.10:
            want_new = 0  # soft acquisition gap (neighbors still carry new visitors)
        else:
            # Mostly new each day; returning share ~18–40%.
            want_return_share = rng.uniform(0.18, 0.40)
            if rng.random() < 0.08:
                # Soft returning spike (loyalty day) without wiping new acquisition.
                want_return_share = min(0.55, want_return_share + rng.uniform(0.08, 0.18))
            want_new = n_visitors - int(round(n_visitors * want_return_share))
            want_new = max(1, want_new)
            if rng.random() < 0.09:
                want_new = min(n_visitors, want_new + rng.randint(2, 10))
        want_new = min(want_new, n_visitors)
        want_return = n_visitors - want_new

        if want_return and returning:
            # Prefer visitors seen in the last ~3 weeks when possible.
            recent = [v for v in returning if (day - visitor_first[v]).days <= 21]
            pool = recent if len(recent) >= min(want_return, len(recent)) else returning
            take = min(want_return, len(pool))
            chosen.extend(rng.sample(pool, take))

        unused = [v for v in visitor_ids if v not in visitor_first]
        need_new = n_visitors - len(chosen)
        new_today = 0
        for v in unused[:need_new]:
            chosen.append(v)
            visitor_first[v] = day
            new_today += 1
        # Mint new sticky IDs when the pool is exhausted — do NOT backfill with returning
        # (that was the Nov-08 cliff: green bars vanished for ~20 days).
        while len(chosen) < n_visitors:
            v = seed_uuid("visitor-extra", f"{day.isoformat()}:{extra_mint}")
            extra_mint += 1
            chosen.append(v)
            visitor_first[v] = day
            new_today += 1

        if new_today == 0:
            zero_new_streak += 1
        else:
            zero_new_streak = 0

        eligible_users = [u for u in users if u.created <= day]
        n_dau = min(dau_for(day, n_visitors), len(eligible_users)) if eligible_users else 0
        # Sticky DAU: keep ~55% of yesterday's actives when still eligible.
        sticky: list[User] = []
        prev = active_by_day.get(day - timedelta(days=1), [])
        if prev and n_dau:
            keep = [u for u in prev if u.created <= day]
            sticky = rng.sample(keep, k=min(len(keep), int(round(n_dau * 0.55))))
        remaining = [u for u in eligible_users if u not in sticky]
        need = max(0, n_dau - len(sticky))
        picked = sticky + (rng.sample(remaining, k=min(need, len(remaining))) if need else [])
        # Always include brand-new signups on their created day.
        for u in eligible_users:
            if u.created == day and u not in picked:
                picked.append(u)
        active_by_day[day] = picked
        day_weights[day] = float(max(1, len(picked)))

        for u in picked:
            emit(
                "INSERT INTO user_activity_days (user_id, activity_date) "
                f"VALUES ('{u.id}'::uuid, '{day.isoformat()}') ON CONFLICT DO NOTHING;"
            )

        linked_users = list(picked)
        for vid in chosen[:n_visitors]:
            uid_sql = "NULL"
            if linked_users and rng.random() < 0.48:
                uid_sql = f"'{rng.choice(linked_users).id}'::uuid"
            # Heavier lognormal + bounce/deep tails so pageviews ≠ k × visitors.
            views = min(28, max(1, int(rng.lognormvariate(0.75, 0.78))))
            roll = rng.random()
            if roll < 0.22:
                views = 1
            elif roll < 0.30:
                views = rng.randint(2, 3)
            elif roll < 0.40:
                views = rng.randint(9, 22)
            first_ts = ts(day)
            dwell = rng.randint(1, 140)
            emit(
                "INSERT INTO site_visits "
                "(visit_date, visitor_id, user_id, page_views, first_seen_at, last_seen_at) "
                f"VALUES ('{day.isoformat()}', '{vid}'::uuid, {uid_sql}, {views}, "
                f"'{first_ts}'::timestamp, "
                f"'{first_ts}'::timestamp + INTERVAL '{dwell} minutes') "
                "ON CONFLICT DO NOTHING;"
            )
        day += timedelta(days=1)

    # Engagement day weights: last 30 complete+today, biased by DAU.
    engagement_weights = {
        d: w for d, w in day_weights.items() if d >= TODAY - timedelta(days=29)
    }
    if not engagement_weights:
        engagement_weights = {TODAY: 1.0}

    def choose() -> Product:
        return pick_product(partner_pools, other, products)

    # --- Activity-weighted cohorts (same DAU series → product funnel stays coherent)
    # Admin “active” = user_activity_days (DAU/WAU/MAU). last_login is not used for those KPIs.
    # site_visits sticky visitor_ids are only loosely linked (~48%) to that day's actives.
    window_7 = TODAY - timedelta(days=6)
    window_30 = TODAY - timedelta(days=29)
    activity_7d: dict[str, int] = {u.id: 0 for u in users}
    activity_30d: dict[str, int] = {u.id: 0 for u in users}
    user_active_days: dict[str, list[date]] = {u.id: [] for u in users}
    for d, actives in active_by_day.items():
        for u in actives:
            user_active_days.setdefault(u.id, []).append(d)
            if d >= window_30:
                activity_30d[u.id] = activity_30d.get(u.id, 0) + 1
            if d >= window_7:
                activity_7d[u.id] = activity_7d.get(u.id, 0) + 1

    def user_w(u: User) -> float:
        return engagement_weight(activity_7d.get(u.id, 0), activity_30d.get(u.id, 0))

    ranked = sorted(
        users,
        key=lambda u: (activity_7d.get(u.id, 0), activity_30d.get(u.id, 0), user_w(u)),
        reverse=True,
    )
    # Power: sticky recent actives (WAU-heavy / MAU-power). Quiet: rarely online.
    power_users = [
        u for u in ranked if activity_7d.get(u.id, 0) >= 3 or activity_30d.get(u.id, 0) >= 8
    ]
    min_power = max(8, int(round(len(users) * 0.14)))
    if len(power_users) < min_power:
        power_users = ranked[:min_power]
    power_ids = {u.id for u in power_users}
    regular_users = [
        u
        for u in ranked
        if u.id not in power_ids and activity_30d.get(u.id, 0) >= 2
    ]
    regular_ids = {u.id for u in regular_users}
    quiet_users = [u for u in ranked if u.id not in power_ids and u.id not in regular_ids]

    # Market mix: most can browse; consult/try denser for power; quiet mostly lurk.
    view_pool = (
        power_users
        + regular_users
        + quiet_users[: max(0, int(round(len(quiet_users) * 0.38)))]
    ) or users
    consult_users = (
        power_users
        + regular_users[: max(1, int(round(len(regular_users) * 0.82)))]
        + quiet_users[: max(0, int(round(len(quiet_users) * 0.10)))]
    ) or ranked[: max(1, int(round(len(users) * 0.55)))]
    try_pool = (
        list(power_users)
        + regular_users[: max(1, int(round(len(regular_users) * 0.52)))]
    ) or consult_users[: max(1, int(round(len(consult_users) * 0.65)))]
    try_ids = {u.id for u in try_pool}
    for u in power_users:
        if u.id not in try_ids:
            try_pool.append(u)
            try_ids.add(u.id)

    emit(
        f"-- activity cohorts: power={len(power_users)} regular={len(regular_users)} "
        f"quiet={len(quiet_users)} view_pool={len(view_pool)} consult={len(consult_users)} "
        f"try_pool={len(try_pool)}"
    )

    def weighted_pick(pool: list[User]) -> User:
        ws = [user_w(u) for u in pool]
        return rng.choices(pool, weights=ws, k=1)[0]

    def pick_user_day(u: User) -> date:
        """Prefer a day this user was actually DAU-active (avoids offline try-ons)."""
        own = [
            d
            for d in user_active_days.get(u.id, [])
            if d >= window_30 and d >= u.created
        ]
        if own and rng.random() < 0.86:
            return rng.choice(own)
        return pick_weighted_day(u, engagement_weights)

    engagement_log: list[tuple[User, Product, date, str | None]] = []  # user, product, day, try_on_id

    # --- PRODUCT_VIEWED (brand CTR denominator); weight toward sticky actives
    for _ in range(TARGET_VIEWS):
        u = weighted_pick(view_pool)
        day = pick_user_day(u)
        product = choose()
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'PRODUCT_VIEWED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{meta({'kind': 'product_view'})}, '{ts(day)}'::timestamp);"
        )

    # Guarantee every power user has ≥1 product view (no “online nhưng không xem gì”).
    for u in power_users:
        day = pick_user_day(u)
        product = choose()
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'PRODUCT_VIEWED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{meta({'kind': 'product_view', 'ensure': 'power'})}, '{ts(day)}'::timestamp);"
        )

    # --- AI consultations
    titles = [
        "Gợi ý đi cà phê",
        "Set đi học gọn",
        "Outfit cuối tuần",
        "Tone trung tính",
        "Mix công sở nhẹ",
        "Streetwear tối giản",
        "Look XIII street",
        "Set Hows basic",
    ]
    rec_events = 0
    while rec_events < TARGET_REC_EVENTS:
        u = weighted_pick(consult_users)
        day = pick_user_day(u)
        rid = str(uuid.uuid4())
        product = choose()
        style = rng.choice(["Casual", "Minimal", "Smart casual", "Streetwear"])
        emit(
            "INSERT INTO recommendations "
            "(id, user_id, title, style_label, confidence, status, saved, stylist_source, created_at) "
            f"VALUES ('{rid}'::uuid, '{u.id}'::uuid, "
            f"{sql_str(rng.choice(titles))}, "
            f"{sql_str(style)}, "
            f"'{rng.choice(['HIGH', 'MEDIUM', 'MEDIUM', 'LOW'])}', 'GENERATED', "
            f"{'TRUE' if rng.random() < 0.18 else 'FALSE'}, 'RULES', "
            f"'{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO recommendation_items "
            "(id, recommendation_id, product_id, role, source_type, display_name, "
            "selected_size, selected_color, price, sort_order) "
            f"VALUES (gen_random_uuid(), '{rid}'::uuid, '{product.id}'::uuid, "
            f"'{rng.choice(['TOP', 'BOTTOM', 'OUTERWEAR', 'DRESS'])}', 'CATALOG', "
            f"{sql_str(product.name[:120] or 'Item')}, "
            f"{sql_str(rng.choice(['S', 'M', 'L']))}, "
            f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be', 'Xám']))}, "
            f"{rng.randint(15, 55) * 10000}, 0);"
        )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, recommendation_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'RECOMMENDATION_GENERATED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{rid}'::uuid, "
            f"{meta({'kind': 'consultation', 'style': style, 'occasion': rng.choice(['cafe', 'school', 'weekend'])})}, "
            f"'{ts(day)}'::timestamp);"
        )
        engagement_log.append((u, product, day, None))
        rec_events += 1

    # Soft consult ensure for ~70% of power users (market: not everyone asks AI).
    for u in power_users:
        if rng.random() > 0.72:
            continue
        day = pick_user_day(u)
        rid = str(uuid.uuid4())
        product = choose()
        style = rng.choice(["Casual", "Minimal", "Smart casual", "Streetwear"])
        emit(
            "INSERT INTO recommendations "
            "(id, user_id, title, style_label, confidence, status, saved, stylist_source, created_at) "
            f"VALUES ('{rid}'::uuid, '{u.id}'::uuid, "
            f"{sql_str(rng.choice(titles))}, "
            f"{sql_str(style)}, "
            f"'{rng.choice(['HIGH', 'MEDIUM', 'MEDIUM', 'LOW'])}', 'GENERATED', "
            f"{'TRUE' if rng.random() < 0.22 else 'FALSE'}, 'RULES', "
            f"'{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO recommendation_items "
            "(id, recommendation_id, product_id, role, source_type, display_name, "
            "selected_size, selected_color, price, sort_order) "
            f"VALUES (gen_random_uuid(), '{rid}'::uuid, '{product.id}'::uuid, "
            f"'{rng.choice(['TOP', 'BOTTOM', 'OUTERWEAR', 'DRESS'])}', 'CATALOG', "
            f"{sql_str(product.name[:120] or 'Item')}, "
            f"{sql_str(rng.choice(['S', 'M', 'L']))}, "
            f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be', 'Xám']))}, "
            f"{rng.randint(15, 55) * 10000}, 0);"
        )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, recommendation_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'RECOMMENDATION_GENERATED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{rid}'::uuid, "
            f"{meta({'kind': 'consultation', 'ensure': 'power'})}, "
            f"'{ts(day)}'::timestamp);"
        )
        engagement_log.append((u, product, day, None))

    # --- AI try-on (daily quotas correlate with DAU; assign to sticky actives on that day)
    raw_tryon_quota: dict[date, int] = {}
    for d, actives in active_by_day.items():
        if d < TODAY - timedelta(days=29):
            continue
        raw_tryon_quota[d] = tryons_for_day(len(actives))
    raw_sum = sum(raw_tryon_quota.values()) or 1
    scale = TARGET_TRY_STARTED / raw_sum
    tryon_quota = {d: max(0, int(round(n * scale))) for d, n in raw_tryon_quota.items()}
    drift = TARGET_TRY_STARTED - sum(tryon_quota.values())
    adjust_days = sorted(tryon_quota.keys(), reverse=True)
    ai = 0
    while drift != 0 and adjust_days:
        d = adjust_days[ai % len(adjust_days)]
        if drift > 0:
            tryon_quota[d] += 1
            drift -= 1
        elif tryon_quota[d] > 0:
            tryon_quota[d] -= 1
            drift += 1
        ai += 1

    try_pool_set = {u.id for u in try_pool}
    tryon_schedule: list[tuple[User, date]] = []
    for d, n in sorted(tryon_quota.items()):
        day_actives = active_by_day.get(d, [])
        day_try = [u for u in day_actives if u.id in try_pool_set]
        # Prefer power users among that day's DAU when filling try-on slots.
        if day_try:
            day_ws = [user_w(u) ** 1.35 for u in day_try]
            for _ in range(n):
                tryon_schedule.append((rng.choices(day_try, weights=day_ws, k=1)[0], d))
        else:
            fallback = [u for u in try_pool if u.created <= d] or try_pool
            for j in range(n):
                tryon_schedule.append((fallback[j % len(fallback)], d))

    # Ensure ~85% of power users get ≥1 try-on (market: power ≠ 100% converters).
    scheduled_ids = {u.id for u, _ in tryon_schedule}
    for u in power_users:
        if u.id in scheduled_ids:
            continue
        if rng.random() > 0.85:
            continue
        own = [d for d in user_active_days.get(u.id, []) if d >= window_30] or [pick_user_day(u)]
        tryon_schedule.append((u, rng.choice(own)))
        scheduled_ids.add(u.id)
    rng.shuffle(tryon_schedule)

    started = 0
    generated = 0
    gallery_plan: list[tuple[User, str, str, Product, date, bool]] = []
    success_target = max(1, int(round(len(tryon_schedule) * TRY_SUCCESS_RATE)))
    fail_target = max(2, len(tryon_schedule) - success_target)
    completed_tryons: list[tuple[User, str, Product, date]] = []

    for u, day in tryon_schedule:
        tid = str(uuid.uuid4())
        product = choose()
        # Occasional second item from another Plus partner for multi-brand metadata realism.
        second: Product | None = None
        if rng.random() < 0.22:
            alts = [p for k, ps in partner_pools.items() if k != product.partner for p in ps]
            if alts:
                second = rng.choice(alts)
            elif other:
                second = rng.choice(other)
        preview_id = str(uuid.uuid4())
        succeed = generated < success_target and (started >= fail_target or rng.random() < TRY_SUCCESS_RATE)
        status = "COMPLETED" if succeed else "FAILED"
        occasion = rng.choice(["Đi cafe", "Đi học", "Cuối tuần", "Đi làm", "Dạo phố", "Hẹn nhẹ"])
        emit(
            "INSERT INTO try_on_requests "
            "(id, user_id, occasion, preferred_fit, status, saved, preview_mode, created_at, updated_at) "
            f"VALUES ('{tid}'::uuid, '{u.id}'::uuid, {sql_str(occasion)}, "
            f"'{rng.choice(['SLIM', 'REGULAR', 'RELAXED', 'OVERSIZE'])}', '{status}', FALSE, "
            f"'OUTFIT_BOARD_ONLY', '{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
            f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{product.id}'::uuid, "
            f"'{rng.choice(['TOP', 'BOTTOM', 'OUTERWEAR'])}', "
            f"{sql_str(rng.choice(['S', 'M', 'L', 'XL']))}, "
            f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be', 'Navy']))});"
        )
        if second:
            emit(
                "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
                f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{second.id}'::uuid, "
                f"'{rng.choice(['BOTTOM', 'OUTERWEAR', 'TOP'])}', "
                f"{sql_str(rng.choice(['S', 'M', 'L']))}, "
                f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be']))});"
            )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'TRY_ON_STARTED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
            f"{meta({'kind': 'try_on_start'})}, '{ts(day)}'::timestamp);"
        )

        if succeed:
            brand_ids = [product.brand_id] + ([second.brand_id] if second else [])
            product_ids = [product.id] + ([second.id] if second else [])
            # Dedupe while preserving order
            brand_ids = list(dict.fromkeys(brand_ids))
            product_ids = list(dict.fromkeys(product_ids))
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, preview_image_url, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'SUCCEEDED', "
                f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                f"UPDATE try_on_requests SET preview_generation_id = '{preview_id}'::uuid "
                f"WHERE id = '{tid}'::uuid;"
            )
            gen_at = ts(day, hour=rng.randint(9, 21))
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'TRY_ON_GENERATED', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                f"{meta({'kind': 'try_on_generated', 'brandIds': brand_ids, 'productIds': product_ids})}, "
                f"'{gen_at}'::timestamp);"
            )
            generated += 1
            completed_tryons.append((u, tid, product, day))
            save = len(gallery_plan) < TARGET_GALLERY and (
                len({g[0].id for g in gallery_plan}) < TARGET_GALLERY_USERS or rng.random() < 0.55
            )
            if save:
                gallery_plan.append((u, tid, preview_id, product, day, True))
        else:
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, error_message, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'FAILED', "
                f"{sql_str('VTON timeout — model queue saturated')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
        started += 1

    # Gallery fill — prefer power/try_pool users so library mirrors sticky actives
    if len(gallery_plan) < TARGET_GALLERY:
        need = TARGET_GALLERY - len(gallery_plan)
        gallery_fill_pool = try_pool or power_users or users
        for i in range(need):
            u = weighted_pick(gallery_fill_pool)
            day = pick_user_day(u)
            if i < TARGET_GALLERY_LAST7 and day < TODAY - timedelta(days=6):
                recent_own = [
                    d for d in user_active_days.get(u.id, []) if d >= TODAY - timedelta(days=6)
                ]
                day = rng.choice(recent_own) if recent_own else max(u.created, TODAY - timedelta(days=rng.randint(0, 6)))
            tid = str(uuid.uuid4())
            preview_id = str(uuid.uuid4())
            product = choose()
            emit(
                "INSERT INTO try_on_requests "
                "(id, user_id, occasion, preferred_fit, status, saved, preview_mode, "
                "preview_generation_id, created_at, updated_at) "
                f"VALUES ('{tid}'::uuid, '{u.id}'::uuid, "
                f"{sql_str(rng.choice(['Đi cafe', 'Cuối tuần', 'Đi học']))}, "
                f"'REGULAR', 'COMPLETED', TRUE, 'OUTFIT_BOARD_ONLY', NULL, "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
                f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{product.id}'::uuid, 'TOP', 'M', "
                f"{sql_str('Đen')});"
            )
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, preview_image_url, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'SUCCEEDED', "
                f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                f"UPDATE try_on_requests SET preview_generation_id = '{preview_id}'::uuid, saved = TRUE "
                f"WHERE id = '{tid}'::uuid;"
            )
            # Always tag gallery-fill try-ons in analytics so wipe can find them without
            # putting SEED_TAG into the visible occasion field.
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'TRY_ON_STARTED', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                f"{meta({'kind': 'gallery_fill_start'})}, '{ts(day)}'::timestamp);"
            )
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'TRY_ON_GENERATED', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                f"{meta({'kind': 'gallery_fill_gen', 'brandIds': [product.brand_id], 'productIds': [product.id]})}, "
                f"'{ts(day)}'::timestamp);"
            )
            completed_tryons.append((u, tid, product, day))
            gallery_plan.append((u, tid, preview_id, product, day, True))

    last7_needed = TARGET_GALLERY_LAST7
    for idx, (u, tid, preview_id, product, day, _) in enumerate(gallery_plan):
        if idx < last7_needed:
            day = TODAY - timedelta(days=rng.randint(0, 6))
            if rng.random() < 0.22:
                day = TODAY - timedelta(days=rng.choice([5, 6]))
        elif (TODAY - day).days < 7:
            day = TODAY - timedelta(days=rng.randint(8, 24))
        day = max(day, u.created)
        gallery_plan[idx] = (u, tid, preview_id, product, day, True)

    by_user: dict[str, list[int]] = {}
    for i, row in enumerate(gallery_plan):
        by_user.setdefault(row[0].id, []).append(i)
    if len(by_user) > TARGET_GALLERY_USERS + 4:
        singles = [uid for uid, idxs in by_user.items() if len(idxs) == 1]
        rng.shuffle(singles)
        drop = set(singles[: max(0, len(by_user) - TARGET_GALLERY_USERS)])
        gallery_plan = [row for row in gallery_plan if row[0].id not in drop]

    gallery_rows: list[tuple[User, str, str, Product, date, str]] = []
    for u, tid, preview_id, product, day, _ in gallery_plan[: TARGET_GALLERY + 6]:
        gid = str(uuid.uuid4())
        emit(
            "INSERT INTO outfit_gallery_images "
            "(id, user_id, try_on_request_id, preview_generation_id, image_url, preview_source, "
            "product_ids, created_at) "
            f"VALUES ('{gid}'::uuid, '{u.id}'::uuid, '{tid}'::uuid, '{preview_id}'::uuid, "
            f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, 'PRODUCT', "
            f"{sql_str(product.id)}, '{ts(day)}'::timestamp);"
        )
        emit(f"UPDATE try_on_requests SET saved = TRUE WHERE id = '{tid}'::uuid;")
        gallery_rows.append((u, tid, preview_id, product, day, gid))

    # --- SIZE / COLOR compared (hesitation signals on brand analytics)
    compare_pool = completed_tryons or [(u, None, choose(), jitter_day(u)) for u in consult_users[:20]]
    for i in range(TARGET_SIZE_COMPARE):
        u, tid, product, day = compare_pool[i % len(compare_pool)]
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'SIZE_COMPARED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{meta({'kind': 'size_compare', 'size': rng.choice(['S', 'M', 'L'])})}, "
            f"'{ts(day)}'::timestamp);"
        )
    for i in range(TARGET_COLOR_COMPARE):
        u, tid, product, day = compare_pool[(i + 3) % len(compare_pool)]
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'COLOR_COMPARED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{meta({'kind': 'color_compare', 'color': rng.choice(['Đen', 'Trắng', 'Be', 'Xám'])})}, "
            f"'{ts(day)}'::timestamp);"
        )

    # --- Outfit likes / dislikes (demand insights)
    for i in range(TARGET_LIKES):
        u, tid, product, day = compare_pool[i % len(compare_pool)]
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'OUTFIT_LIKED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{meta({'kind': 'outfit_liked'})}, '{ts(day)}'::timestamp);"
        )
    for i in range(TARGET_DISLIKES):
        u, tid, product, day = compare_pool[(i + 7) % len(compare_pool)]
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'OUTFIT_DISLIKED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{meta({'kind': 'outfit_disliked'})}, '{ts(day)}'::timestamp);"
        )

    # --- Buy clicks + brand leads (funnel + Plus leads). Prefer users who already engaged.
    buy_users = [row[0] for row in completed_tryons] or consult_users
    used_lead_keys: set[tuple[str, str, date]] = set()
    buy_n = 0
    attempts = 0
    while buy_n < TARGET_BUY_CLICKS and attempts < TARGET_BUY_CLICKS * 8:
        attempts += 1
        if completed_tryons and rng.random() < 0.72:
            u, tid, product, day = rng.choice(completed_tryons)
            # buy shortly after try-on
            day = min(TODAY, day + timedelta(days=rng.randint(0, 2)))
        else:
            u = buy_users[buy_n % len(buy_users)]
            product = choose()
            day = jitter_day(u, 28)
            tid = None
        key = (u.id, product.id, day)
        if key in used_lead_keys:
            continue
        used_lead_keys.add(key)
        click_id = str(uuid.uuid4())
        size = rng.choice(["S", "M", "L", "XL"])
        color = rng.choice(["Đen", "Trắng", "Be", "Xám", "Navy"])
        confirmed = rng.random() < 0.17
        confirmed_sql = (
            f"TRUE, '{ts(day)}'::timestamp" if confirmed else "FALSE, NULL"
        )
        emit(
            "INSERT INTO buy_click_events "
            "(id, user_id, product_id, try_on_request_id, selected_size, selected_color, "
            "source_page, purchase_url, channel, purchased_confirmed, purchased_confirmed_at, created_at) "
            f"VALUES ('{click_id}'::uuid, '{u.id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{sql_str(size)}, {sql_str(color)}, {sql_str(SOURCE_PAGE)}, "
            f"{sql_str(product.purchase_url)}, 'WEB', {confirmed_sql}, '{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'BUY_CLICKED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{sql_uuid(tid)}, "
            f"{meta({'kind': 'buy_click', 'channel': 'WEB'})}, '{ts(day)}'::timestamp);"
        )
        # Light redirect companion event (dropoff charts).
        if rng.random() < 0.92:
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'REDIRECT_CLICK', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
                f"{sql_uuid(tid)}, "
                f"{meta({'kind': 'redirect'})}, '{ts(day)}'::timestamp);"
            )
        elif rng.random() < 0.35:
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'REDIRECT_FAILED', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
                f"{meta({'kind': 'redirect_failed'})}, '{ts(day)}'::timestamp);"
            )

        # Consent + lead for partner brands (and some others) — skip unique conflicts.
        if rng.random() < 0.78:
            emit(
                "INSERT INTO consent_records (id, user_id, consent_type, consent_version, accepted, created_at) "
                f"SELECT gen_random_uuid(), '{u.id}'::uuid, 'BRAND_LEAD_SHARING', '2026-01', TRUE, "
                f"'{ts(u.created)}'::timestamp "
                f"WHERE NOT EXISTS ("
                f"  SELECT 1 FROM consent_records "
                f"  WHERE user_id = '{u.id}'::uuid AND consent_type = 'BRAND_LEAD_SHARING' AND accepted = TRUE"
                f");"
            )
            sold_sql = (
                f"'{ts(day)}'::timestamptz" if confirmed and rng.random() < 0.55 else "NULL"
            )
            emit(
                "INSERT INTO brand_leads "
                "(id, brand_id, product_id, user_id, buy_click_event_id, size, color, "
                "created_at, lead_date, confirmed_sold_at) "
                f"VALUES (gen_random_uuid(), '{product.brand_id}'::uuid, '{product.id}'::uuid, "
                f"'{u.id}'::uuid, '{click_id}'::uuid, {sql_str(size)}, {sql_str(color)}, "
                f"'{ts(day)}'::timestamptz, '{day.isoformat()}', {sold_sql}) "
                "ON CONFLICT DO NOTHING;"
            )
        buy_n += 1

    # --- Stylist chat mentioning partner brands
    stylist_prompts = [
        ("Mix áo Hows với quần XIII được không?", "Em gợi ý set Hows basic tee + quần XIII Elements denim — form streetwear gọn, hợp đi cafe cuối tuần."),
        ("Muốn look streetwear giống XIII Elements", "Em chọn hoodie / tee XIII Elements tone đen xám, phối short hoặc jean form rộng."),
        ("Hows tee nào dễ mặc đi học?", "Em nghiêng về Hows basic logo tee — cotton dày vừa, dễ phối quần kaki hoặc jean."),
        ("Outfit tối giản nhưng có điểm nhấn", "Em đề xuất Hows artwork tee cream với quần charcoal crop XIII — contrast nhẹ, không ồn."),
        ("Tư vấn set đi chơi tối", "Em nghĩ denim jacket XIII Elements + Hows basic short — trẻ và dễ di chuyển."),
        ("Brand nào trên FitMe đáng thử?", "Hai brand partner đang hot là XIII Elements và Hows — em có thể ghép set từ cả hai."),
    ]
    for i in range(TARGET_STYLIST):
        u = weighted_pick(consult_users)
        day = pick_user_day(u)
        cid = seed_uuid("stylist", i)
        prompt, reply = stylist_prompts[i % len(stylist_prompts)]
        # Bias titles toward partners ~68% (no seed marker in display title)
        if rng.random() < PARTNER_SHARE:
            title = rng.choice(
                [
                    "Chat XIII / Hows",
                    "Tư vấn Hows",
                    "Look XIII Elements",
                ]
            )
        else:
            title = "Tư vấn outfit"
        t0 = ts(day, hour=rng.randint(9, 20))
        emit(
            "INSERT INTO stylist_conversations (id, user_id, title, created_at, updated_at) "
            f"VALUES ('{cid}'::uuid, '{u.id}'::uuid, {sql_str(title)}, "
            f"'{t0}'::timestamptz, '{t0}'::timestamptz);"
        )
        emit(
            "INSERT INTO stylist_messages (id, conversation_id, role, type, content, created_at) "
            f"VALUES (gen_random_uuid(), '{cid}'::uuid, 'user', 'text', {sql_str(prompt)}, "
            f"'{t0}'::timestamptz);"
        )
        emit(
            "INSERT INTO stylist_messages (id, conversation_id, role, type, content, created_at) "
            f"VALUES (gen_random_uuid(), '{cid}'::uuid, 'assistant', 'text', {sql_str(reply)}, "
            f"'{t0}'::timestamptz);"
        )

    # --- Community posts from gallery (partner-biased captions; no seed marker in copy)
    captions = [
        "Set XIII Elements hôm nay",
        "Hows tee + jean — ổn hơn mình nghĩ",
        "Mix partner brand trên FitMe",
        "Streetwear tối giản cuối tuần",
        "Thử Hows basic logo",
        "Look denim XIII Elements",
    ]
    post_src = gallery_rows[:]
    rng.shuffle(post_src)
    # Prefer partner gallery rows
    post_src.sort(key=lambda r: 0 if r[3].partner else 1)
    for i, (u, tid, _preview, product, day, gid) in enumerate(post_src[:TARGET_COMMUNITY_POSTS]):
        post_id = seed_uuid("community", i)
        share = seed_share_code(i)
        likes = rng.randint(3, 27)
        views = likes * rng.randint(5, 11) + rng.randint(12, 70)
        caption = captions[i % len(captions)]
        if product.partner is None and rng.random() < 0.5:
            caption = "Outfit thường ngày"
        emit(
            "INSERT INTO community_posts "
            "(id, user_id, gallery_image_id, try_on_request_id, share_code, title, caption, "
            "style_label, occasion, brand_ids, product_ids, image_url, visibility, "
            "like_count, comment_count, view_count, created_at, updated_at) "
            f"VALUES ('{post_id}'::uuid, '{u.id}'::uuid, '{gid}'::uuid, '{tid}'::uuid, "
            f"{sql_str(share)}, {sql_str(rng.choice(['Outfit hôm nay', 'Set mới', 'Mix street', None]))}, "
            f"{sql_str(caption)}, "
            f"{sql_str(rng.choice(['Casual', 'Streetwear', 'Minimal']))}, "
            f"{sql_str(rng.choice(['Đi học', 'Cuối tuần', 'Đi cafe']))}, "
            f"{sql_str(product.brand_id)}, {sql_str(product.id)}, "
            f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, 'PUBLIC', "
            f"0, 0, {views}, '{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
        )
        likers = rng.sample(users, k=min(likes, len(users)))
        for liker in likers:
            if liker.id == u.id:
                continue
            emit(
                "INSERT INTO community_post_likes (post_id, user_id, created_at) "
                f"VALUES ('{post_id}'::uuid, '{liker.id}'::uuid, '{ts(day)}'::timestamp) "
                "ON CONFLICT DO NOTHING;"
            )
        emit(
            f"UPDATE community_posts SET like_count = "
            f"(SELECT COUNT(*) FROM community_post_likes WHERE post_id = '{post_id}'::uuid) "
            f"WHERE id = '{post_id}'::uuid;"
        )
        for saver in rng.sample(users, k=min(rng.randint(1, 6), len(users))):
            if saver.id == u.id:
                continue
            emit(
                "INSERT INTO community_post_saves (post_id, user_id, created_at) "
                f"VALUES ('{post_id}'::uuid, '{saver.id}'::uuid, '{ts(day)}'::timestamp) "
                "ON CONFLICT DO NOTHING;"
            )

    emit("COMMIT;")

    partner_ids_sql = ",".join(f"'{b}'::uuid" for b in sorted(partner_brand_ids)) or "'00000000-0000-0000-0000-000000000000'::uuid"
    emit(
        f"""
SELECT
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='RECOMMENDATION_GENERATED') AS consultations,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_STARTED') AS try_started,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_GENERATED') AS try_generated,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='PRODUCT_VIEWED') AS views,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='BUY_CLICKED') AS buy_clicked,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='OUTFIT_LIKED') AS likes,
  (SELECT COUNT(*) FROM stylist_conversations WHERE id IN ({stylist_ids_sql})) AS stylist,
  (SELECT COUNT(*) FROM community_posts WHERE id IN ({community_ids_sql})) AS seed_posts,
  (SELECT COUNT(*) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_total,
  (SELECT COUNT(*) FROM brands WHERE status='PENDING') AS pending_brands,
  (SELECT COUNT(*) FROM products WHERE status='PENDING_REVIEW') AS pending_products,
  (SELECT COUNT(*) FROM brands WHERE catalog_key LIKE '{CATALOG_KEY}%') AS seed_pending_brands,
  (SELECT COUNT(*) FROM site_visits WHERE visit_date = CURRENT_DATE) AS visits_today,
  (SELECT COUNT(*) FROM user_activity_days WHERE activity_date = CURRENT_DATE) AS dau_today,
  (SELECT COUNT(DISTINCT user_id) FROM user_activity_days
     WHERE activity_date >= CURRENT_DATE - 6) AS wau,
  (SELECT COUNT(DISTINCT user_id) FROM user_activity_days
     WHERE activity_date >= CURRENT_DATE - 29) AS mau,
  (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE days >= 2) / NULLIF(COUNT(*),0), 1)
     FROM (SELECT visitor_id, COUNT(*) AS days FROM site_visits
           WHERE visit_date >= CURRENT_DATE - 29 GROUP BY visitor_id) x) AS return_pct_30d;

-- partner share of seeded analytics (metadata seed tag)
SELECT event_type,
  COUNT(*) FILTER (WHERE brand_id IN ({partner_ids_sql})) AS partner,
  COUNT(*) AS total,
  ROUND(100.0 * COUNT(*) FILTER (WHERE brand_id IN ({partner_ids_sql})) / NULLIF(COUNT(*),0), 1) AS partner_pct
FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}'
  AND event_type IN (
    'RECOMMENDATION_GENERATED','TRY_ON_STARTED','TRY_ON_GENERATED',
    'PRODUCT_VIEWED','BUY_CLICKED','OUTFIT_LIKED'
  )
GROUP BY event_type
ORDER BY event_type;
"""
    )


if __name__ == "__main__":
    main()
