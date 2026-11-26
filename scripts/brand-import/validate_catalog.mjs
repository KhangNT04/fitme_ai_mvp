#!/usr/bin/env node
/**
 * Validate brand/catalog JSON before merge into fashion-catalog.json.
 *
 * Usage: node scripts/brand-import/validate_catalog.mjs <file.json>
 *
 * Accepts:
 * - Full catalog { brands: [{ products: [...] }] }
 * - Single brand { key, name, products: [...] }
 * - Flat { products: [...] }
 */
import fs from "node:fs";
import path from "node:path";

const file = process.argv[2];
if (!file) {
  console.error("Usage: node scripts/brand-import/validate_catalog.mjs <file.json>");
  process.exit(2);
}

let data;
try {
  data = JSON.parse(fs.readFileSync(path.resolve(file), "utf8"));
} catch (e) {
  console.error(`Invalid JSON: ${e.message}`);
  process.exit(2);
}

/** @param {unknown} v */
function isNonEmptyString(v) {
  return typeof v === "string" && v.trim().length > 0;
}

/** @param {unknown} v */
function isUrlList(v) {
  if (!Array.isArray(v) || v.length === 0) return false;
  return v.every((u) => isNonEmptyString(u) && /^https?:\/\//i.test(u.trim()));
}

/** @param {unknown} root */
function collectProducts(root) {
  /** @type {Array<{ product: Record<string, unknown>; path: string }>} */
  const out = [];
  if (Array.isArray(root)) {
    root.forEach((p, i) => out.push({ product: p, path: `[${i}]` }));
    return out;
  }
  if (root && typeof root === "object") {
    const obj = /** @type {Record<string, unknown>} */ (root);
    if (Array.isArray(obj.products)) {
      obj.products.forEach((p, i) => out.push({ product: /** @type {Record<string, unknown>} */ (p), path: `products[${i}]` }));
    }
    if (Array.isArray(obj.brands)) {
      obj.brands.forEach((b, bi) => {
        const brand = /** @type {Record<string, unknown>} */ (b);
        const bkey = brand.key ?? bi;
        if (Array.isArray(brand.products)) {
          brand.products.forEach((p, pi) =>
            out.push({
              product: /** @type {Record<string, unknown>} */ (p),
              path: `brands[${bkey}].products[${pi}]`,
            }),
          );
        }
      });
    }
  }
  return out;
}

const items = collectProducts(data);
if (items.length === 0) {
  console.error("No products found (expected brands[].products, products[], or array of products).");
  process.exit(1);
}

const errors = [];
for (const { product, path: pPath } of items) {
  if (!isNonEmptyString(product.name)) {
    errors.push(`${pPath}: missing or empty "name"`);
  }
  if (!isNonEmptyString(product.purchaseUrl) || !/^https?:\/\//i.test(String(product.purchaseUrl).trim())) {
    errors.push(`${pPath}: missing or invalid "purchaseUrl" (must be http(s))`);
  }
  if (!isUrlList(product.images)) {
    errors.push(`${pPath}: "images" must be a non-empty array of http(s) URLs`);
  }
  if (!isNonEmptyString(product.tryOnImage) || !/^https?:\/\//i.test(String(product.tryOnImage).trim())) {
    errors.push(`${pPath}: missing or invalid "tryOnImage" (must be http(s) URL)`);
  }
}

if (errors.length) {
  console.error(`Validation failed (${errors.length} issue(s)):\n${errors.map((e) => `  - ${e}`).join("\n")}`);
  process.exit(1);
}

console.log(`OK: ${items.length} product(s) passed required fields (name, purchaseUrl, images, tryOnImage).`);