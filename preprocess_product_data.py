"""LifeLens AI nutrition preprocessing.

Run from the project root:
    python preprocess_product_data.py

Reads products_india_progress.json and writes products_india_processed.json
plus preprocessing_report.json. The original source file is never modified.

Missing/invalid nutrition values are estimated only from a sufficiently
supported shared Open Food Facts category. There is deliberately NO global
all-food fallback. Valid source zeros are preserved. If no reliable category
median exists, the value remains unavailable.
"""

import json
import math
import os
import time
import urllib.request
import urllib.error
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "raw" / "product_data"
INPUT_FILE = DATA_DIR / "products_india_progress.json"
OUTPUT_FILE = DATA_DIR / "products_india_processed.json"
REPORT_FILE = DATA_DIR / "preprocessing_report.json"

# Nutrient values are per 100 g. These are broad validity guards, not health limits.
FIELDS = {
    "sugars_100g": 100.0,
    "salt_100g": 100.0,
    "saturated-fat_100g": 100.0,
    "fat_100g": 100.0,
    "energy-kcal_100g": 900.0,
}
MIN_CATEGORY_SUPPORT = 10
USER_AGENT = "LifeLensAI-StudentProject/1.0 (nutrition data preprocessing)"


def valid_number(value, upper_limit):
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and 0 <= value <= upper_limit
    )


def category_tags(product):
    """Return taxonomy tags in OFF-provided order (specific tags are usually last)."""
    tags = product.get("categories_hierarchy") or product.get("categories_tags") or []
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    # Keep order, remove duplicates and malformed entries.
    return list(dict.fromkeys(tag.strip().lower() for tag in tags
                              if isinstance(tag, str) and tag.strip()))


def build_category_values(products):
    values = defaultdict(lambda: defaultdict(list))
    valid_counts = Counter()
    invalid_counts = Counter()
    missing_counts = Counter()
    zero_counts = Counter()

    for product in products:
        nutriments = product.get("nutriments") or {}
        tags = category_tags(product)
        for field, upper in FIELDS.items():
            value = nutriments.get(field)
            if value is None:
                missing_counts[field] += 1
                continue
            if not valid_number(value, upper):
                invalid_counts[field] += 1
                continue
            valid_counts[field] += 1
            if value == 0:
                zero_counts[field] += 1
            for tag in tags:
                values[tag][field].append(float(value))

    medians = {}
    supports = {}
    for tag, fields in values.items():
        medians[tag] = {}
        supports[tag] = {}
        for field, observations in fields.items():
            medians[tag][field] = median(observations)
            supports[tag][field] = len(observations)
    return medians, supports, valid_counts, invalid_counts, missing_counts, zero_counts


def choose_estimate(tags, field, medians, supports):
    # Prefer the most specific shared tag with at least MIN_CATEGORY_SUPPORT
    # original, valid observations for this exact nutrient.
    for tag in reversed(tags):
        count = supports.get(tag, {}).get(field, 0)
        if count >= MIN_CATEGORY_SUPPORT:
            return medians[tag][field], tag, count
    return None



def fetch_image_url(barcode):
    """Try one Open Food Facts lookup; return only a real HTTPS image URL."""
    if not barcode:
        return None
    url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json?fields=image_url"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if payload.get("status") == 1:
            product = payload.get("product") or {}
            image = product.get("image_url") or product.get("image_front_url")
            if isinstance(image, str) and image.startswith("https://"):
                return image
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        pass
    return None


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input not found: {INPUT_FILE}")
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        source = json.load(f)
    source_products = source.get("products")
    if not isinstance(source_products, list):
        raise ValueError("Input JSON must contain a products list.")

    # Deep-copy through JSON so source data and nested fields remain untouched.
    working = json.loads(json.dumps(source, ensure_ascii=False))
    products = working["products"]
    (medians, supports, valid_counts, invalid_counts,
     missing_counts, zero_counts) = build_category_values(products)

    filled = Counter()
    replaced_invalid = Counter()
    unresolved = Counter()
    method_support = defaultdict(Counter)

    for product in products:
        nutriments = product.setdefault("nutriments", {})
        tags = category_tags(product)
        audit = {}
        for field, upper in FIELDS.items():
            value = nutriments.get(field)
            missing = value is None
            invalid = not missing and not valid_number(value, upper)
            if not missing and not invalid:
                continue

            selected = choose_estimate(tags, field, medians, supports)
            if selected is None:
                unresolved[field] += 1
                continue

            estimate, source_category, sample_count = selected
            estimate = round(float(estimate), 4)
            audit[field] = {
                "original_value": value,
                "imputed_value": estimate,
                "method": "category_median",
                "source_category": source_category,
                "sample_count": sample_count,
                "is_estimated": True,
            }
            nutriments[field] = estimate
            filled[field] += 1
            method_support[field][sample_count] += 1
            if invalid:
                replaced_invalid[field] += 1

        if audit:
            product["nutrition_imputation"] = audit
        else:
            product.pop("nutrition_imputation", None)

    # Preserve the previous optional image-recovery behavior. Set
    # LIFELENS_SKIP_IMAGE_LOOKUP=1 to run fully offline / avoid API calls.
    image_missing_before = 0
    image_recovered = 0
    image_lookup_errors = 0
    if os.environ.get("LIFELENS_SKIP_IMAGE_LOOKUP") != "1":
        for product in products:
            image = product.get("image_url")
            if isinstance(image, str) and image.startswith("https://"):
                continue
            image_missing_before += 1
            barcode = product.get("code") or product.get("barcode")
            recovered = fetch_image_url(barcode)
            if recovered:
                product["image_url"] = recovered
                product["image_url_source"] = "Open Food Facts barcode lookup"
                image_recovered += 1
            else:
                image_lookup_errors += 1
            time.sleep(1.2)

    working["preprocessing"] = {
        "method": "supported_category_median_only",
        "minimum_category_support": MIN_CATEGORY_SUPPORT,
        "global_median_fallback": False,
        "nutrition_fields": list(FIELDS),
        "imputed_values_are_estimates": True,
        "valid_zero_values_preserved": True,
        "original_dataset": INPUT_FILE.name,
        "output_dataset": OUTPUT_FILE.name,
    }

    report = {
        "input_file": str(INPUT_FILE),
        "output_file": str(OUTPUT_FILE),
        "product_count": len(products),
        "minimum_category_support": MIN_CATEGORY_SUPPORT,
        "nutrition_missing_in_source": dict(missing_counts),
        "invalid_values_detected_in_source": dict(invalid_counts),
        "valid_source_values": dict(valid_counts),
        "valid_zero_values_preserved": dict(zero_counts),
        "filled_using_supported_category_median": dict(filled),
        "invalid_values_replaced": dict(replaced_invalid),
        "still_unavailable_no_reliable_category": dict(unresolved),
        "global_fallback_used": False,
        "images_missing_before": image_missing_before,
        "images_recovered": image_recovered,
        "images_still_missing_or_lookup_failed": image_lookup_errors,
        "notes": [
            "Original source dataset was not modified.",
            "Only category medians supported by at least the configured number of valid source records were used.",
            "No global all-food median was used.",
            "Valid source zeros were preserved and were not treated as missing.",
            "Estimated values include source category and sample-count audit metadata.",
            "Values without a sufficiently supported category remain missing; frontend should show Not available.",
        ],
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(working, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("PREPROCESSING COMPLETE")
    print(f"Products processed: {len(products)}")
    print(f"Minimum category support: {MIN_CATEGORY_SUPPORT}")
    print("Global median fallback: DISABLED")
    if os.environ.get("LIFELENS_SKIP_IMAGE_LOOKUP") == "1":
        print("Image lookup: skipped (offline test mode)")
    else:
        print(f"Images recovered: {image_recovered}/{image_missing_before}")
    for field in FIELDS:
        print(f"{field}: filled={filled[field]}, unavailable={unresolved[field]}, invalid_replaced={replaced_invalid[field]}")
    print(f"Valid source zero values preserved: {sum(zero_counts.values())}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Report: {REPORT_FILE}")
    print("Original source dataset remains unchanged.")


if __name__ == "__main__":
    main()
