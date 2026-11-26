#!/usr/bin/env node
/**
 * Convert a flat CSV of products into a single-brand JSON draft for validate_catalog.mjs.
 *
 * Usage:
 *   node scripts/brand-import/csv_to_brand_json.mjs <products.csv> [--key slug] [--name "Brand"] [--out brand.json]
 *
 * Required CSV headers (case-insensitive): name, purchaseUrl, images, tryOnImage
 * Optional: price, category, itemId, description
 * images: pipe-separated URLs (https://a|https://b)
 */
import fs from "node:fs";
import path from "node:path";

function usage(code = 2) {
  console.error(
    "Usage: node scripts/brand-import/csv_to_brand_json.mjs <products.csv> [--key slug] [--name \"Brand\"] [--out file.json]",
  );
  process.exit(code);
}

const args = process.argv.slice(2);
if (args.length === 0 || args.includes("-h") || args.includes("--help")) usage(args.length ? 0 : 2);

const csvPath = args[0];
let key = "brand-draft";
let name = "Brand Draft";
let outPath = "";
for (let i = 1; i < args.length; i++) {
  if (args[i] === "--key") key = args[++i];
  else if (args[i] === "--name") name = args[++i];
  else if (args[i] === "--out") outPath = args[++i];
  else usage();
}
if (!outPath) {
  outPath = path.join(path.dirname(path.resolve(csvPath)), `${key}.json`);
}

function parseCsv(text) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) throw new Error("CSV needs a header row and at least one data row");
  const headers = splitCsvLine(lines[0]).map((h) => h.trim().toLowerCase());
  return lines.slice(1).map((line, idx) => {
    const cols = splitCsvLine(line);
    /** @type {Record<string, string>} */
    const row = {};
    headers.forEach((h, i) => {
      row[h] = (cols[i] ?? "").trim();
    });
    row.__line = String(idx + 2);
    return row;
  });
}

/** Minimal CSV splitter: supports quoted fields with commas. */
function splitCsvLine(line) {
  const out = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"' && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cur += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

const raw = fs.readFileSync(path.resolve(csvPath), "utf8");
const rows = parseCsv(raw);
const products = rows.map((row) => {
  const images = (row.images || "")
    .split("|")
    .map((u) => u.trim())
    .filter(Boolean);
  /** @type {Record<string, unknown>} */
  const product = {
    name: row.name,
    purchaseUrl: row.purchaseurl || row.purchase_url,
    images,
    tryOnImage: row.tryonimage || row.try_on_image || row.tryon_image,
  };
  if (row.itemid || row.item_id) product.itemId = row.itemid || row.item_id;
  if (row.price) product.price = Number(row.price) || row.price;
  if (row.category) product.category = row.category;
  if (row.description) product.description = row.description;
  return product;
});

const brand = {
  key,
  name,
  ownerEmail: `${key}@example.invalid`,
  products,
};

fs.writeFileSync(outPath, JSON.stringify(brand, null, 2) + "\n", "utf8");
console.log(`Wrote ${products.length} product(s) → ${outPath}`);
console.log(`Next: node scripts/brand-import/validate_catalog.mjs ${outPath}`);
