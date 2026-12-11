"""Safely enrich missing LifeLens nutrition values from Open Food Facts.

Run from the project root:
    python enrich_nutrition_data.py

Reads data/raw/product_data/products_india_progress.json and writes
products_india_enriched.json. The original file is never modified.
"""
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "raw" / "product_data"
INPUT_FILE = DATA_DIR / "products_india_progress.json"
OUTPUT_FILE = DATA_DIR / "products_india_enriched.json"
API = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
HEADERS = {"User-Agent": "LifeLensAI/1.0 (educational MCA project)"}

# Values used by the current LifeLens comparison/recommendation features.
FIELDS = {
    "sugars_100g": ("sugars_100g",),
    "salt_100g": ("salt_100g",),
    "saturated-fat_100g": ("saturated-fat_100g",),
    "fat_100g": ("fat_100g",),
    "energy-kcal_100g": ("energy-kcal_100g",),
}

def valid_source_value(value):
    # Zero is a valid reported value. Do not accept strings, NaN or negatives.
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0

def fetch_product(barcode):
    request = Request(API.format(barcode=barcode), headers=HEADERS)
    with urlopen(request, timeout=25) as response:
        return json.load(response)

def main():
    if not INPUT_FILE.exists():
        raise SystemExit(f"Input not found: {INPUT_FILE}\nPut this script in the project root.")

    with INPUT_FILE.open("r", encoding="utf-8") as f:
        payload = json.load(f)
    products = payload.get("products", [])
    stats = {field: {"missing_before": 0, "filled": 0} for field in FIELDS}
    api_checked = 0
    api_not_found = 0
    api_errors = 0

    for index, product in enumerate(products, start=1):
        nutrition = product.setdefault("nutriments", {})
        missing = []
        for field in FIELDS:
            value = nutrition.get(field)
            if not valid_source_value(value):
                stats[field]["missing_before"] += 1
                missing.append(field)

        if not missing:
            continue
        barcode = product.get("code")
        if not barcode:
            continue

        try:
            result = fetch_product(str(barcode))
            api_checked += 1
            if result.get("status") != 1:
                api_not_found += 1
                continue
            remote_nutrition = (result.get("product") or {}).get("nutriments") or {}
            for field in missing:
                candidate = remote_nutrition.get(field)
                if valid_source_value(candidate):
                    nutrition[field] = candidate
                    stats[field]["filled"] += 1
            time.sleep(0.15)  # be polite to the public API
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            api_errors += 1
            print(f"API issue for {barcode}: {exc}")
            time.sleep(1)

        if index % 50 == 0:
            print(f"Checked {index}/{len(products)} products...")

    # Add provenance for transparency; do not claim estimated values are measured.
    payload["products"] = products
    payload["product_count"] = len(products)
    payload["nutrition_enrichment"] = {
        "method": "Barcode lookup in Open Food Facts; only source-reported *_100g values copied",
        "estimated_values_used": False,
        "unavailable_values": "left missing; not replaced with zero or averages",
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp = OUTPUT_FILE.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    temp.replace(OUTPUT_FILE)

    print("\nEnrichment finished. Original dataset was not changed.")
    print(f"Products: {len(products)} | API lookups: {api_checked} | Not found: {api_not_found} | Errors: {api_errors}")
    print("\nField results (missing before -> filled from source):")
    for field, values in stats.items():
        print(f"{field}: {values['missing_before']} -> {values['filled']}")
    print(f"\nNew dataset: {OUTPUT_FILE}")
    print("IMPORTANT: Check your backend's dataset path before switching it to this new file.")

if __name__ == "__main__":
    main()
