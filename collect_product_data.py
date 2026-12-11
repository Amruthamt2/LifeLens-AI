
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# Existing LifeLens-AI project
ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "data" / "raw" / "product_data"
OUTPUT_FILE = OUTPUT_DIR / "products_india.json"
PROGRESS_FILE = OUTPUT_DIR / "products_india_progress.json"

TARGET = 1000
BATCH_SIZE = 100
MAX_RETRIES = 5

# Open Food Facts product search API
API_URL = "https://world.openfoodfacts.org/api/v2/search"

FIELDS = [
    "code",
    "product_name",
    "brands",
    "categories_tags",
    "ingredients_text",
    "allergens_tags",
    "nutriments",
    "image_url",
    "image_ingredients_url",
    "countries_tags",
    "quantity",
]

HEADERS = {
    "User-Agent": "LifeLensAI/1.0 (educational MCA project)"
}


def load_existing():
    if PROGRESS_FILE.exists():
        with PROGRESS_FILE.open("r", encoding="utf-8") as f:
            saved = json.load(f)
        return saved.get("products", [])

    if OUTPUT_FILE.exists():
        with OUTPUT_FILE.open("r", encoding="utf-8") as f:
            saved = json.load(f)
        return saved.get("products", [])

    return []


def save_products(products):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": "Open Food Facts",
        "source_url": "https://world.openfoodfacts.org/data",
        "country_filter": "India",
        "target": TARGET,
        "product_count": len(products),
        "products": products,
    }

    # Save to a temporary file before replacing progress.
    temp = PROGRESS_FILE.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    temp.replace(PROGRESS_FILE)


def fetch_page(page):
    params = {
        "countries_tags_en": "india",
        "page": page,
        "page_size": BATCH_SIZE,
        "fields": ",".join(FIELDS),
    }
    url = API_URL + "?" + urlencode(params)

    for attempt in range(MAX_RETRIES):
        try:
            request = Request(url, headers=HEADERS)
            with urlopen(request, timeout=45) as response:
                return json.load(response)

        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504):
                raise
            wait = min(5 * (2 ** attempt), 60)
            print(f"HTTP {exc.code}; retrying in {wait}s...")
            time.sleep(wait)

        except (URLError, TimeoutError, OSError) as exc:
            wait = min(5 * (2 ** attempt), 60)
            print(f"Network error: {exc}; retrying in {wait}s...")
            time.sleep(wait)

    print(f"Could not retrieve page {page}.")
    return None


def main():
    products = load_existing()
    unique = {
        str(p.get("code")): p
        for p in products
        if p.get("code")
    }

    print(f"Existing products loaded: {len(unique)}")

    page = 1
    while len(unique) < TARGET:
        print(f"Fetching page {page}...")
        result = fetch_page(page)

        if result is None:
            save_products(list(unique.values()))
            print("Stopped safely. Progress has been saved.")
            print("Run this script again later to retry.")
            return

        items = result.get("products", [])
        if not items:
            print("No more products returned.")
            break

        for product in items:
            code = product.get("code")
            name = product.get("product_name")
            ingredients = product.get("ingredients_text")
            nutrition = product.get("nutriments")

            # Keep usable packaged-food records only.
            if not code or not name or not ingredients:
                continue
            if not isinstance(nutrition, dict) or not nutrition:
                continue

            product["data_source"] = "Open Food Facts"
            unique[str(code)] = product

            if len(unique) >= TARGET:
                break

        save_products(list(unique.values()))
        print(f"Usable unique products saved: {len(unique)}")
        page += 1
        time.sleep(2)

    products = list(unique.values())[:TARGET]
    save_products(products)

    # Final output is separate from the progress file.
    final_payload = {
        "source": "Open Food Facts",
        "source_url": "https://world.openfoodfacts.org/data",
        "country_filter": "India",
        "product_count": len(products),
        "products": products,
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(final_payload, f, ensure_ascii=False, indent=2)

    print("\nCollection finished.")
    print(f"Products saved: {len(products)}")
    print(f"Output: {OUTPUT_FILE}")

    if len(products) < TARGET:
        print("Fewer than 1,000 usable products were available.")


if __name__ == "__main__":
    main()
