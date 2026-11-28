#!/usr/bin/env python3
"""Seed Platform Health + Outfit Photo Library + brand-portal engagement for admin System Overview.

Dashboard wiring (AnalyticsService / GalleryService / BrandCustomerMetricsService):
  - Tư vấn AI     = analytics_events WHERE event_type = 'RECOMMENDATION_GENERATED'
  - Thử mặc AI    = analytics_events WHERE event_type = 'TRY_ON_STARTED'
  - Try-on success feel also needs TRY_ON_GENERATED (+ some FAILED preview_generations)
  - Thư viện ảnh  = outfit_gallery_images (deleted_at IS NULL)
  - Brand portal  = PRODUCT_VIEWED, BUY_CLICKED, OUTFIT_LIKED/DISLIKED, SIZE/COLOR_COMPARED,
                    buy_click_events + brand_leads, TRY_ON_GENERATED metadata brandIds

Partner bias: ~60–75% of engagement attaches to XIII Elements + HOWS products (detected by
brand name), with XIII deliberately uplifted vs raw catalog share. Remaining activity spreads
across other approved brands. Pending moderation stays on synthetic non-partner brands.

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

# Approximate targets given ~145 users / ~141 active (with market noise).
TARGET_VIEWS = 287
TARGET_REC_EVENTS = 113
TARGET_TRY_STARTED = 53
TRY_SUCCESS_RATE = 0.89
TARGET_GALLERY = 47
TARGET_GALLERY_USERS = 34
TARGET_GALLERY_LAST7 = 13
TARGET_BUY_CLICKS = 41
TARGET_LIKES = 43
TARGET_DISLIKES = 14
TARGET_SIZE_COMPARE = 19
TARGET_COLOR_COMPARE = 23
TARGET_STYLIST = 27
TARGET_COMMUNITY_POSTS = 16
PENDING_PRODUCTS = 14

# Partner share of product-linked activity (within 60–75%).
PARTNER_SHARE = 0.68
# Within partner picks: uplift XIII vs tiny catalog share (~9% of partner SKUs).
XIII_WITHIN_PARTNER = 0.43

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
    partner: str | None  # "xiii" | "hows" | None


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


def classify_partner(brand_name: str) -> str | None:
    n = (brand_name or "").strip().lower()
    if "xiii" in n or "13 elements" in n or "xiiielements" in n:
        return "xiii"
    if n == "hows" or n.startswith("hows ") or "hows®" in n or n == "hows.":
        return "hows"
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
    xiii: list[Product],
    hows: list[Product],
    other: list[Product],
    all_products: list[Product],
) -> Product:
    """Weighted pick: ~PARTNER_SHARE partners, XIII uplifted inside that bucket."""
    partner_pool_ok = bool(xiii or hows)
    other_ok = bool(other)
    roll = rng.random()
    if partner_pool_ok and (not other_ok or roll < PARTNER_SHARE):
        if xiii and hows:
            return rng.choice(xiii if rng.random() < XIII_WITHIN_PARTNER else hows)
        return rng.choice(xiii or hows)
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
    rng.shuffle(users)

    xiii = [p for p in products if p.partner == "xiii"]
    hows = [p for p in products if p.partner == "hows"]
    other = [p for p in products if p.partner is None]
    partner_brand_ids = {p.brand_id for p in xiii + hows}

    emit("-- FitMe admin overview activity seed (idempotent, partner-biased)")
    emit(f"-- seed={SEED} tag={SEED_TAG} generated={datetime.now(timezone.utc).isoformat()}")
    emit(
        f"-- partners: xiii_skus={len(xiii)} hows_skus={len(hows)} other_skus={len(other)} "
        f"target_partner_share={PARTNER_SHARE} xiii_within_partner={XIII_WITHIN_PARTNER}"
    )
    if not xiii and not hows:
        emit("-- WARNING: no XIII/HOWS products detected by brand_name; falling back to uniform picks")
    emit("BEGIN;")

    stylist_ids_sql = ", ".join(f"'{seed_uuid('stylist', i)}'::uuid" for i in range(TARGET_STYLIST))
    community_ids_sql = ", ".join(
        f"'{seed_uuid('community', i)}'::uuid" for i in range(TARGET_COMMUNITY_POSTS)
    )
    pending_brand_ids = [seed_uuid("brand", b["key"]) for b in PENDING_BRAND_DEFS]
    pending_brand_ids_sql = ", ".join(f"'{bid}'::uuid" for bid in pending_brand_ids)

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

-- recommendations linked to this seed (via analytics) + legacy title tags
DELETE FROM recommendation_items
WHERE recommendation_id IN (
  SELECT recommendation_id FROM analytics_events
  WHERE metadata->>'seed' = '{SEED_TAG}' AND recommendation_id IS NOT NULL
  UNION
  SELECT id FROM recommendations WHERE title LIKE '%[{SEED_TAG}]%'
);
DELETE FROM recommendations
WHERE id IN (
  SELECT recommendation_id FROM analytics_events
  WHERE metadata->>'seed' = '{SEED_TAG}' AND recommendation_id IS NOT NULL
)
OR title LIKE '%[{SEED_TAG}]%';

UPDATE try_on_requests
SET preview_generation_id = NULL
WHERE id IN (
        SELECT try_on_request_id FROM analytics_events
        WHERE metadata->>'seed' = '{SEED_TAG}' AND try_on_request_id IS NOT NULL
   )
   OR occasion = '[{SEED_TAG}]'
   OR preview_generation_id IN (
        SELECT id FROM preview_generations
        WHERE error_message LIKE '%[{SEED_TAG}]%'
           OR preview_image_url LIKE '%#seed={SEED_TAG}%'
   );

DELETE FROM preview_generations
WHERE error_message LIKE '%[{SEED_TAG}]%'
   OR preview_image_url LIKE '%#seed={SEED_TAG}%'
   OR try_on_request_id IN (
        SELECT try_on_request_id FROM analytics_events
        WHERE metadata->>'seed' = '{SEED_TAG}' AND try_on_request_id IS NOT NULL
   )
   OR try_on_request_id IN (
        SELECT id FROM try_on_requests WHERE occasion = '[{SEED_TAG}]'
   );

DELETE FROM try_on_items
WHERE try_on_request_id IN (
  SELECT try_on_request_id FROM analytics_events
  WHERE metadata->>'seed' = '{SEED_TAG}' AND try_on_request_id IS NOT NULL
  UNION
  SELECT id FROM try_on_requests WHERE occasion = '[{SEED_TAG}]'
  UNION
  SELECT try_on_request_id FROM preview_generations
  WHERE preview_image_url LIKE '%#seed={SEED_TAG}%'
);
DELETE FROM try_on_requests
WHERE id IN (
  SELECT try_on_request_id FROM analytics_events
  WHERE metadata->>'seed' = '{SEED_TAG}' AND try_on_request_id IS NOT NULL
)
OR occasion = '[{SEED_TAG}]'
OR id IN (
  SELECT try_on_request_id FROM preview_generations
  WHERE preview_image_url LIKE '%#seed={SEED_TAG}%'
);

DELETE FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}'
   OR event_type = 'demo.try_on';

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
"""
    )

    # --- pending moderation queue (synthetic non-partner brands)
    for i, brand in enumerate(PENDING_BRAND_DEFS):
        bid = pending_brand_ids[i]
        created = TODAY - timedelta(days=rng.randint(1, 9))
        emit(
            "INSERT INTO brands "
            "(id, name, description, website_url, instagram_url, contact_email, contact_phone, "
            "status, catalog_key, catalog_managed, created_at, updated_at) "
            f"VALUES ('{bid}'::uuid, {sql_str(brand['name'])}, "
            f"{sql_str(brand['description'])}, "
            f"{sql_str(brand['website'])}, {sql_str(brand['instagram'])}, "
            f"{sql_str(brand['email'])}, {sql_str(brand['phone'])}, 'PENDING', "
            f"{sql_str(CATALOG_KEY)}, FALSE, "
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

    def choose() -> Product:
        return pick_product(xiii, hows, other, products)

    # Shared cohort: same users appear across views → consult → try-on → buy → gallery.
    consult_users = users[: max(1, int(round(len(users) * 0.71)))]
    view_users = users[: max(1, int(round(len(users) * 0.88)))]
    engagement_log: list[tuple[User, Product, date, str | None]] = []  # user, product, day, try_on_id

    # --- PRODUCT_VIEWED (brand CTR denominator)
    for i in range(TARGET_VIEWS):
        u = view_users[i % len(view_users)]
        day = jitter_day(u, 30)
        product = choose()
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'PRODUCT_VIEWED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, "
            f"{meta({'kind': 'product_view'})}, '{ts(day)}'::timestamp);"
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
        u = consult_users[rec_events % len(consult_users)]
        day = jitter_day(u, 30)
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

    # --- AI try-on
    try_pool = consult_users[: max(1, int(round(len(consult_users) * 0.52)))]
    extras = [u for u in users if u not in try_pool]
    while len(try_pool) < min(TARGET_TRY_STARTED, len(users)):
        if not extras:
            break
        try_pool.append(extras.pop(0))

    started = 0
    generated = 0
    gallery_plan: list[tuple[User, str, str, Product, date, bool]] = []
    success_target = max(1, int(round(TARGET_TRY_STARTED * TRY_SUCCESS_RATE)))
    fail_target = max(2, TARGET_TRY_STARTED - success_target)
    completed_tryons: list[tuple[User, str, Product, date]] = []

    while started < TARGET_TRY_STARTED:
        u = try_pool[started % len(try_pool)]
        day = jitter_day(u, 28)
        tid = str(uuid.uuid4())
        product = choose()
        # Occasional second item from the other partner for multi-brand metadata realism.
        second: Product | None = None
        if rng.random() < 0.22:
            if product.partner == "xiii" and hows:
                second = rng.choice(hows)
            elif product.partner == "hows" and xiii:
                second = rng.choice(xiii)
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

    # Gallery fill
    if len(gallery_plan) < TARGET_GALLERY:
        need = TARGET_GALLERY - len(gallery_plan)
        for i in range(need):
            u = users[i % len(users)]
            day = TODAY - timedelta(days=rng.randint(0, 6) if i < TARGET_GALLERY_LAST7 else rng.randint(7, 27))
            day = max(day, u.created)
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
        u = consult_users[i % len(consult_users)]
        day = jitter_day(u, 30)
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
  (SELECT COUNT(*) FROM brands WHERE catalog_key = '{CATALOG_KEY}') AS seed_pending_brands;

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
