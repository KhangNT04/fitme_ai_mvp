-- Week 8 load indexes: product child tables + try-on by user/time.
CREATE INDEX IF NOT EXISTS idx_product_images_product ON product_images(product_id);
CREATE INDEX IF NOT EXISTS idx_product_variants_product ON product_variants(product_id);
CREATE INDEX IF NOT EXISTS idx_size_charts_product ON size_charts(product_id);
CREATE INDEX IF NOT EXISTS idx_try_on_requests_user_created ON try_on_requests(user_id, created_at);
