import sqlite3
import hashlib
import json
import re
import sys
import os
import urllib.request
import urllib.error
from io import BytesIO
from pathlib import Path
from typing import Literal
from backend.db.database import check_database_connection
from backend.db.operations import (
    save_scan_history,
    get_scan_history,
    get_product_analysis_cache,
    save_product_analysis_cache,
    get_ai_summary_cache,
    save_ai_summary_cache,
)
from backend.auth.auth_router import router as auth_router

import numpy as np
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from PIL import Image, UnidentifiedImageError
from rapidocr import RapidOCR

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))

PRODUCTS_PATH = (
    ROOT / "data" / "raw" / "product_data" / "products_india_processed.json"
)

app = FastAPI(
    title="LifeLens AI API",
    description="Ingredient extraction, OCR, product analysis and alternatives",
    version="1.2.0",
)

app.include_router(auth_router)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    from ingredient_extractor import extract_ingredients

    INGREDIENT_MODEL_AVAILABLE = True
    MODEL_ERROR = None
except Exception as exc:
    extract_ingredients = None
    INGREDIENT_MODEL_AVAILABLE = False
    MODEL_ERROR = str(exc)

try:
    OCR_ENGINE = RapidOCR()
    OCR_ERROR = None
except Exception as exc:
    OCR_ENGINE = None
    OCR_ERROR = str(exc)


class IngredientRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class IngredientExplanationRequest(BaseModel):
    ingredients: list[str] = Field(min_length=1, max_length=50)




def explain_with_local_ai_batch(ingredients: list[str]):
    """Explain ingredients using local Ollama and cache successful results."""

    ollama_url = os.getenv(
        "OLLAMA_URL",
        "http://127.0.0.1:11434/api/generate"
    )
    model_name = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

    cache_path = ROOT / "data" / "ingredient_explanations.db"
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    output = {}

    def cache_key(ingredient):
        value = f"v1|{model_name}|{ingredient.casefold().strip()}"
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def get_cached(key):
        with sqlite3.connect(cache_path, timeout=10) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS ingredient_cache (
                    cache_key TEXT PRIMARY KEY,
                    explanation TEXT NOT NULL
                )
            """)
            row = connection.execute(
                "SELECT explanation FROM ingredient_cache WHERE cache_key = ?",
                (key,)
            ).fetchone()

        if row:
            try:
                return json.loads(row[0])
            except json.JSONDecodeError:
                return None
        return None

    def save_cached(key, explanation):
        with sqlite3.connect(cache_path, timeout=10) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS ingredient_cache (
                    cache_key TEXT PRIMARY KEY,
                    explanation TEXT NOT NULL
                )
            """)
            connection.execute(
                """
                INSERT OR REPLACE INTO ingredient_cache
                (cache_key, explanation)
                VALUES (?, ?)
                """,
                (key, json.dumps(explanation, ensure_ascii=False))
            )

    for ingredient in ingredients:
        key = cache_key(ingredient)

        cached = get_cached(key)
        if cached:
            output[ingredient.casefold()] = cached
            continue

        prompt = (
            "You are LifeLens AI, a friendly food-label guide speaking directly to a person. "
            "Explain this packaged-food ingredient in warm, natural, everyday language: "
            + json.dumps(ingredient, ensure_ascii=False)
            + ". Return one JSON object with exactly these fields: "
            "ingredient, category, what, why, note. "
            "Make each explanation easy to understand and genuinely useful, as if a helpful person were explaining it. "
            "Avoid textbook jargon, robotic wording, and unnecessary warnings. "
            "Explain what it is and why it is used in food. "
            "If the exact identity is unclear, say so plainly rather than inventing facts. Do not give medical advice."
        )

        payload = json.dumps({
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1}
        }).encode("utf-8")

        request = urllib.request.Request(
            ollama_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        for attempt in range(2):
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    result = json.loads(response.read().decode("utf-8"))

                content = json.loads(result.get("response", "{}"))

                if isinstance(content, dict) and isinstance(
                    content.get("explanations"), list
                ):
                    content = next(
                        (item for item in content["explanations"]
                         if isinstance(item, dict)),
                        {}
                    )

                required = ("category", "what", "why", "note")

                if isinstance(content, dict) and all(
                    isinstance(content.get(field), str)
                    and content[field].strip()
                    for field in required
                ):
                    explanation = {
                        field: content[field].strip()
                        for field in required
                    }
                    output[ingredient.casefold()] = explanation
                    save_cached(key, explanation)
                    break

            except (
                urllib.error.URLError,
                TimeoutError,
                json.JSONDecodeError,
                OSError,
                ValueError
            ):
                continue

    return output



class ProductAnalysisRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=200)
    barcode: str | None = Field(default=None, max_length=64)
    age: int = Field(ge=1, le=120)
    dietary_preferences: list[str] = Field(default_factory=list)


class AISummaryRequest(BaseModel):
    kind: Literal["comparison", "alternatives", "nutrition", "dietary", "alternative_reason"]
    facts: dict = Field()


def load_products():
    if not PRODUCTS_PATH.exists():
        return []

    try:
        with PRODUCTS_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, list):
            return [p for p in data if isinstance(p, dict)]

        if isinstance(data, dict):
            for key in ("products", "data", "items"):
                if isinstance(data.get(key), list):
                    return [p for p in data[key] if isinstance(p, dict)]
    except (OSError, json.JSONDecodeError):
        pass

    return []


def get_value(product, *keys):
    nutriments = product.get("nutriments", {})
    if not isinstance(nutriments, dict):
        nutriments = {}

    for key in keys:
        value = product.get(key)
        if value is not None and value != "":
            return value

    for key in keys:
        value = nutriments.get(key)
        if value is not None and value != "":
            return value

    return None

def product_name(product):
    return str(
        get_value(product, "product_name", "product_name_en", "name")
        or "Unnamed product"
    ).strip()


def product_brand(product):
    return str(get_value(product, "brands", "brand") or "").strip()


def product_ingredients(product):
    return str(
        get_value(
            product,
            "ingredients_text",
            "ingredients_text_en",
            "ingredients",
        )
        or ""
    )

def product_image_url(product):
    for key in (
        "image_url",
        "image_front_url",
        "image_front_small_url",
    ):
        value = product.get(key)

        if isinstance(value, str) and value.startswith(("http://", "https://")):
            return value

    return None

def get_age_group(age):
    if age is None or not 1 <= int(age) <= 120:
        raise ValueError("Age must be between 1 and 120.")

    age = int(age)

    if age < 18:
        return "Child"
    elif age < 60:
        return "Adult"
    return "Senior"
   


def get_nutrition(product):
    fields = {
        "energy_kcal_100g": (
            "energy-kcal_100g",
            "energy_kcal_100g",
            "energy-kcal_value",
        ),
        "sugars_100g": ("sugars_100g", "sugars"),
        "salt_100g": ("salt_100g", "salt"),
        "fat_100g": ("fat_100g", "fat"),
        "saturated_fat_100g": ("saturated-fat_100g", "saturated_fat_100g"),
        "proteins_100g": ("proteins_100g", "proteins"),
        "carbohydrates_100g": ("carbohydrates_100g", "carbohydrates"),
        "fiber_100g": ("fiber_100g", "fiber"),
        "sodium_100g": ("sodium_100g", "sodium"),
    }

    result = {}
    for output_key, source_keys in fields.items():
        value = get_value(product, *source_keys)
        try:
            number = float(value) if value is not None else None
            result[output_key] = (
                number if number is not None and np.isfinite(number) else None
            )
        except (TypeError, ValueError):
            result[output_key] = None

    # Convert sodium to salt only when salt itself is unavailable.
    # Some records store sodium in grams; others may contain milligram values.
    # Values above 10 are treated as mg/100 g, then converted to salt equivalent.
    if result["salt_100g"] is None and result["sodium_100g"] is not None:
        sodium = result["sodium_100g"]
        sodium_g = sodium / 1000.0 if sodium > 10 else sodium
        result["salt_100g"] = sodium_g * 2.5

    # Some source records store salt in mg/100 g despite the field name.
    # Convert those obvious mg-scale values to g/100 g before validation.
    if result["salt_100g"] is not None and 100 < result["salt_100g"] <= 100000:
        result["salt_100g"] = result["salt_100g"] / 1000.0

    # A zero saturated-fat value alongside substantial total fat can be a
    # missing/default value in crowdsourced product records. Treat it as
    # unknown for comparison rather than giving the product an artificial
    # advantage. The original dataset is not modified.
    if (
        result["saturated_fat_100g"] == 0
        and result["fat_100g"] is not None
        and result["fat_100g"] > 0
    ):
        result["saturated_fat_100g"] = None

    # Reject clearly impossible nutrition values rather than presenting them
    # as reliable facts. Genuine zero values in other fields are retained.
    plausible_ranges = {
        "energy_kcal_100g": (0, 900),
        "sugars_100g": (0, 100),
        "salt_100g": (0, 100),
        "fat_100g": (0, 100),
        "saturated_fat_100g": (0, 100),
        "proteins_100g": (0, 100),
        "carbohydrates_100g": (0, 100),
        "fiber_100g": (0, 100),
        "sodium_100g": (0, 10000),
    }
    for key, (minimum, maximum) in plausible_ranges.items():
        value = result[key]
        if value is not None and not minimum <= value <= maximum:
            result[key] = None

    return result


def get_nutrition_estimates(product):
    """Return provenance for nutrition values estimated during preprocessing."""
    audit = product.get("nutrition_imputation", {})
    if not isinstance(audit, dict):
        return {}

    field_mapping = {
        "energy-kcal_100g": "energy_kcal_100g",
        "sugars_100g": "sugars_100g",
        "salt_100g": "salt_100g",
        "fat_100g": "fat_100g",
        "saturated-fat_100g": "saturated_fat_100g",
    }

    estimates = {}

    for source_field, output_field in field_mapping.items():
        details = audit.get(source_field)

        if isinstance(details, dict) and details.get("is_estimated") is True:
            estimates[output_field] = {
                "is_estimated": True,
                "method": details.get("method"),
            }

    return estimates

def nutrition_completeness(product):
    nutrition = get_nutrition(product)
    important = [
        "energy_kcal_100g",
        "sugars_100g",
        "salt_100g",
        "fat_100g",
        "saturated_fat_100g",
        "proteins_100g",
        "carbohydrates_100g",
    ]
    return sum(nutrition[key] is not None for key in important)


def find_product_matches(query, products):
    query = query.strip().lower()
    if not query:
        return []

    exact = [
        p for p in products
        if product_name(p).lower() == query
    ]
    if exact:
        return sorted(
            exact,
            key=nutrition_completeness,
            reverse=True,
        )

    matching = [
        p for p in products
        if query in product_name(p).lower()
        or query in product_brand(p).lower()
    ]

    # Prefer the closest name match, then records with more nutrition data.
    matching.sort(
        key=lambda p: (
            0 if query in product_name(p).lower() else 1,
            abs(len(product_name(p)) - len(query)),
            -nutrition_completeness(p),
        )
    )
    return matching


def ingredient_list(text):
    if not text or not INGREDIENT_MODEL_AVAILABLE:
        return []

    try:
        extracted = extract_ingredients(text)
        if not isinstance(extracted, (list, tuple)):
            return []

        # Remove exact duplicates while preserving the model's original order.
        cleaned = []
        seen = set()
        for item in extracted:
            value = re.sub(r"\s+", " ", str(item)).strip(" ,;:.")
            key = value.casefold()
            if value and key not in seen:
                cleaned.append(value)
                seen.add(key)
        return cleaned
    except Exception:
        return []
def candidate_matches_preferences(product, preferences):
    selected = {
        re.sub(r"[\s_-]+", " ", str(p).casefold()).strip()
        for p in preferences
    }

    if not selected:
        return True

   
    ingredients = f"{product_name(product)} {product_ingredients(product)}".strip()
    

    # Do not assume a product is suitable when its ingredients are missing.
    if not ingredients:
        return False

    checks = {
        "vegetarian": [
            r"\bmeat\b", r"\bfish\b", r"\bchicken\b",
            r"\bgelatin\b", r"\blard\b", r"\btallow\b",
            r"\banimal fat\b", r"\brennet\b"
        ],
        "vegan": [
            r"\bmilk\b", r"\bmilk solids\b", r"\bwhey\b",
            r"\bcasein(?:ate)?s?\b", r"\bbutter\b",
            r"\bcheese\b", r"\bcream\b", r"\blactose\b",
            r"\bghee\b", r"\bcurd\b", r"\byogurt\b",
            r"\byoghurt\b", r"\begg\b", r"\bhoney\b",
            r"\bgelatin\b", r"\bmeat\b", r"\bfish\b",
            r"\bchicken\b", r"\blard\b", r"\btallow\b"
        ],
        "dairy free": [
            r"\bmilk\b", r"\bmilk solids\b", r"\bwhey\b",
            r"\bcasein(?:ate)?s?\b", r"\bbutter\b",
            r"\bcheese\b", r"\bcream\b", r"\blactose\b",
            r"\bghee\b", r"\bcurd\b", r"\byogurt\b",
            r"\byoghurt\b"
        ],
        "gluten free": [
            r"\bwheat\b", r"\bmaida\b", r"\bbarley\b",
            r"\brye\b", r"\bmalt\b", r"\bgluten\b"
        ]
    }

    for preference, patterns in checks.items():
        if preference in selected:
            if any(re.search(pattern, ingredients, re.IGNORECASE)
                   for pattern in patterns):
                return False

    return True

def analyse_product(product, age, preferences, all_products):
    nutrition = get_nutrition(product)
    ingredients_text = product_ingredients(product)
    ingredients = ingredient_list(ingredients_text)

    flags = []
    warnings = []
    preference_text = " ".join(
    str(value).strip().casefold()
    for value in preferences
    if str(value).strip()
)
    sugar = nutrition["sugars_100g"]
    salt = nutrition["salt_100g"]
    saturated_fat = nutrition["saturated_fat_100g"]

    if sugar is not None and sugar > 15:
        flags.append("High sugar per 100 g")
    if salt is not None and salt > 1.5:
        flags.append("High salt per 100 g")
    if saturated_fat is not None and saturated_fat > 5:
        flags.append("High saturated fat per 100 g")
    elif (
        saturated_fat is None
        and get_value(product, "saturated-fat_100g", "saturated_fat_100g") == 0
        and nutrition["fat_100g"] is not None
        and nutrition["fat_100g"] > 0
    ):
        flags.append(
            "Saturated fat is recorded as 0 despite non-zero total fat; "
            "verify the package label"
        )

   
   
    # Dietary preference screening
    ingredient_lower = str(ingredients_text or "").casefold()

    allergen_parts = []
    for field in ("allergens", "allergens_en", "allergens_tags",
                  "traces", "traces_tags"):
        value = get_value(product, field)
        if isinstance(value, list):
            allergen_parts.extend(str(item) for item in value)
        elif value:
            allergen_parts.append(str(value))

    allergen_text = " ".join(allergen_parts).casefold()

    def has_term(text, terms):
        return any(
            re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", text)
            for term in terms
        )

    if "dairy-free" in preference_text:
        if has_term(ingredient_lower, ("milk", "whey", "casein", "butter",
                                       "cheese", "cream", "milk powder")):
            warnings.append("Dairy ingredient detected. Not suitable for a dairy-free preference.")
        elif has_term(allergen_text, ("milk",)):
            warnings.append("Milk allergen or trace information detected. Check the package before choosing.")

    if "gluten-free" in preference_text:
        if has_term(ingredient_lower + " " + allergen_text,
                    ("wheat", "maida", "barley", "rye", "gluten")):
            warnings.append("Possible gluten-containing ingredient or allergen detected. Check the package.")

    if "vegan" in preference_text:
        if has_term(ingredient_lower, ("milk", "whey", "casein", "butter",
                                       "cheese", "cream", "egg", "honey", "gelatin")):
            warnings.append("Possible animal-derived ingredient detected. Check its source.")

    if "vegetarian" in preference_text:
        if has_term(ingredient_lower, ("gelatin", "meat", "fish", "chicken")):
            warnings.append("Possible non-vegetarian ingredient detected. Verify the label.")


    # Group related products into broad food types. This allows a savoury snack
    # to match another savoury snack (for example, Kurkure and a namkeen mix),
    # while keeping biscuits separate from beverages and other unrelated foods.
    def category_for(item):
        raw_tags = get_value(item, "categories_tags")
        if isinstance(raw_tags, list):
            tags = {
                str(tag).strip().casefold().removeprefix("en:")
                for tag in raw_tags if str(tag).strip()
            }
        else:
            tags = set()

        name = product_name(item).casefold()
        generic = str(get_value(item, "generic_name", "generic_name_en") or "").casefold()
        description = f"{name} {generic}"

        # Explicit product-name clues prevent misleading broad/secondary tags
        # from placing a drink or biscuit into the wrong group.
        if re.search(r"\b(oreo|biscuit|biscuits|cookie|cookies|cracker|parle-g|marie gold|good day)\b", description):
            return "biscuits"
        if re.search(r"\b(kurkure|lays|lay's|chips|crisps|puffcorn|extruded snack|namkeen|mixture|bhujia|dal moth|panchratan|moong dal|mung dal|chana dal|masala peanuts)\b", description):
            return "savoury_snacks"
        if re.search(r"\b(fruit juice|fruit drink|mango drink|nectar|maaza)\b", description):
            return "fruit_drinks"
        if re.search(r"\b(soft drink|soda|carbonated drink|water|beverage)\b", description):
            return "beverages"
        if re.search(r"\b(chocolate milk|flavoured milk|milkshake)\b", description):
            return "dairy_beverages"

        # Beverage tags are handled before other food tags.
        if tags.intersection({"chocolate-milks", "flavoured-milks", "dairy-drinks", "milkshakes"}):
            return "dairy_beverages"
        if tags.intersection({"fruit-juices", "fruit-drinks", "fruit-nectars"}):
            return "fruit_drinks"
        if tags.intersection({"soft-drinks", "carbonated-drinks", "waters", "beverages"}):
            return "beverages"

        tag_groups = (
            ("biscuits", {"biscuits", "cookies", "crackers", "sweet-biscuits", "savory-biscuits"}),
            ("savoury_snacks", {
                "potato-chips", "crisps", "chips", "extruded-snacks", "puffed-salty-snacks",
                "namkeen", "namkeens", "fried-snacks", "fried-foods", "salty-snacks",
                "fried-legumes", "roasted-legumes", "legume-snacks", "fried-peas",
                "fried-chickpeas"
            }),
            ("chocolate", {"chocolates", "chocolate", "milk-chocolates", "dark-chocolates",
                           "white-chocolates", "chocolate-bars"}),
            ("cakes", {"cakes", "cake", "cupcakes", "muffins", "brownies", "pastries"}),
            ("candies", {"candies", "candy", "toffees", "caramels", "gums", "chewing-gums", "jellies"}),
            ("ice_cream", {"ice-creams", "ice-cream", "sorbets"}),
            ("cereal_bars", {"cereal-bars", "energy-bars", "protein-bars"}),
            ("spreads", {"peanut-butters", "nut-butters", "legume-butters"}),
            ("cereals", {"breakfast-cereals", "oat-flakes", "mueslis", "granolas"}),
            ("bread", {"breads", "loaves", "buns"}),
            ("dairy", {"yogurts", "yoghurts", "curds", "milks", "buttermilks", "cheeses",
                       "fermented-milk-products", "dairy-desserts"}),
        )
        for group, group_tags in tag_groups:
            if tags.intersection(group_tags):
                return group

        # Conservative name fallback for records with incomplete taxonomy.
        fallback_rules = (
            ("biscuits", ("oreo", "biscuit", "cookie", "cracker", "monaco", "good day",
                           "parle-g", "hide and seek", "hide & seek", "marie gold")),
            ("savoury_snacks", ("kurkure", "lays", "lay's", "chips", "crisps", "puffcorn",
                                "extruded snack", "namkeen", "mixture", "bhujia", "dal moth",
                                "panchratan", "moong dal", "mung dal", "chana dal", "masala peanuts")),
            ("fruit_drinks", ("fruit drink", "fruit juice", "mango drink", "nectar", "maaza")),
            ("beverages", ("beverage", "soft drink", "soda", "water")),
            ("dairy_beverages", ("flavoured milk", "chocolate milk", "milkshake")),
            ("chocolate", ("chocolate", "chocobakes", "bournville", "dairy milk", "5 star", "5star", "perk", "gems")),
            ("cakes", ("cake", "muffin", "pastry", "brownie", "cupcake")),
            ("candies", ("candy", "candies", "toffee", "gums")),
            ("ice_cream", ("ice cream", "ice-cream", "sorbet")),
            ("cereal_bars", ("cereal bar", "energy bar", "protein bar")),
            ("spreads", ("peanut butter", "nut butter")),
            ("cereals", ("cereal", "muesli", "granola", "oats", "corn flakes")),
            ("bread", ("bread", "loaf", "bun", "roll")),
            ("dairy", ("yogurt", "yoghurt", "dahi", "curd", "buttermilk", "cheese", "butter", "milk")),
        )
        for group, terms in fallback_rules:
            if any(term in description for term in terms):
                return group
        return None

    current_name = product_name(product).casefold()
    current_category = category_for(product)
    alternatives = []

    
    weights = {
        "sugars_100g": 0.35,
        "salt_100g": 0.15,
        "saturated_fat_100g": 0.20,
        "fat_100g": 0.15,
        "energy_kcal_100g": 0.15,
    }

    labels = {
        "sugars_100g": ("sugar", "g/100 g"),
        "salt_100g": ("salt", "g/100 g"),
        "saturated_fat_100g": ("saturated fat", "g/100 g"),
        "fat_100g": ("total fat", "g/100 g"),
        "energy_kcal_100g": ("energy", "kcal/100 g"),
    }

    comparable_fields = tuple(weights.keys())

    for candidate in all_products:
        if candidate is product:
            continue

        candidate_name = product_name(candidate)
        if candidate_name.casefold() == current_name:
            continue
        if not candidate_matches_preferences(candidate, preferences):
            continue

        if not current_category or category_for(candidate) != current_category:
            continue

        candidate_nutrition = get_nutrition(candidate)

        known_fields = [
            field for field in comparable_fields
            if nutrition.get(field) is not None
            and candidate_nutrition.get(field) is not None
            and nutrition[field] >= 0
            and candidate_nutrition[field] >= 0
        ]

        if len(known_fields) < 2:
            continue

        improvements = [
            field for field in known_fields
            if candidate_nutrition[field] < nutrition[field]
        ]

        worsened = [
            field for field in known_fields
            if candidate_nutrition[field] > nutrition[field]
        ]

        # Permit transparent trade-offs: a candidate may be higher in one
        # measure if its weighted overall change is still favourable. The UI
        # lists every higher/lower value so users can judge the trade-off.
        if not improvements:
            continue

        weighted_score = 0.0
        available_weight = 0.0
        comparisons = []

        for field in known_fields:
            current_value = nutrition[field]
            candidate_value = candidate_nutrition[field]
            weight = weights[field]

            scale = max(abs(current_value), 1.0)
            change = (candidate_value - current_value) / scale

            weighted_score += change * weight
            available_weight += weight

            comparisons.append(
                (field, current_value, candidate_value)
            )

        if available_weight == 0:
            continue

        score = weighted_score / available_weight
        if score >= 0:
            continue

        reason_parts = []

        for field, current_value, candidate_value in comparisons:
            label, unit = labels[field]

            if candidate_value < current_value:
                reason_parts.append(
                    f"lower {label} ({candidate_value:g} vs "
                    f"{current_value:g} {unit})"
                )
            elif candidate_value > current_value:
                reason_parts.append(
                    f"higher {label} ({candidate_value:g} vs "
                    f"{current_value:g} {unit}); compare carefully"
                )

        if not reason_parts:
            reason_parts.append("No nutritional improvement found")

        alternatives.append({
            "name": candidate_name,
            "brand": product_brand(candidate) or None,
            "image_url": product_image_url(candidate),
            "sugars_100g": candidate_nutrition["sugars_100g"],
            "salt_100g": candidate_nutrition["salt_100g"],
            "saturated_fat_100g": candidate_nutrition["saturated_fat_100g"],
            "fat_100g": candidate_nutrition["fat_100g"],
            "energy_kcal_100g": candidate_nutrition["energy_kcal_100g"],
            "nutrition_estimates": get_nutrition_estimates(candidate),
            "proteins_100g": candidate_nutrition["proteins_100g"],
            "reason": "; ".join(reason_parts) + ".",
            "_score": score,
        })

    # Keep one representative per product family. Normalize packaging/name
    # noise and collapse near-identical names from the same brand.
    def family_parts(item):
        brand = re.sub(r"[^a-z0-9]+", " ", str(item.get("brand") or "").casefold()).strip()
        name = re.sub(r"[^a-z0-9]+", " ", str(item.get("name") or "").casefold()).strip()
        ignored = {
            "original", "product", "biscuit", "biscuits", "cookie", "cookies",
            "pack", "packet", "family", "value", "classic", "regular",
            "small", "large", "new", " mrp", "", "g", "gm", "kg", "ml",
        }
        tokens = [token for token in name.split() if token not in ignored and not token.isdigit()]
        return brand, set(tokens)

    alternatives.sort(key=lambda item: item["_score"])
    unique_alternatives = []
    seen = []
    for item in alternatives:
        brand, tokens = family_parts(item)
        duplicate = False
        for seen_brand, seen_tokens in seen:
            if brand and brand == seen_brand and tokens and seen_tokens:
                overlap = len(tokens & seen_tokens) / max(1, len(tokens | seen_tokens))
                if overlap >= 0.80 or tokens == seen_tokens:
                    duplicate = True
                    break
        if duplicate:
            continue
        seen.append((brand, tokens))
        unique_alternatives.append(item)
    alternatives = unique_alternatives

    for alternative in alternatives:
        alternative.pop("_score", None)

    alternatives = alternatives[:5]
    age_group = get_age_group(age)
    age_notes = {
        "child": (
            "For children, consider age-appropriate portions and ask a qualified "
            "health professional for individual dietary advice."
        ),
        "adult": (
            "Use the available nutrition values and your dietary preferences "
            "to compare products; this age group alone does not determine needs."
        ),
        "senior": (
            "Consider individual dietary needs and portion sizes. Age alone "
            "does not determine whether a product is suitable."
        ),
    }

    if sugar is None:
        alternative_note = (
            "A lower-sugar comparison cannot be made because this product's "
            "sugar value is missing from the dataset."
        )
    elif not alternatives:
        alternative_note = (
            "No same-category product with enough comparable nutrition data and "
            "at least one lower recorded measure was found in the local dataset."
        )
    else:
        alternative_note = (
            "Alternatives are matched within the same broad food group (for example, "
            "biscuits with biscuits and savoury snacks with related savoury snacks). "
            "Candidates need at least two comparable recorded nutrition values and "
            "at least one lower value. Weighted ranking allows visible trade-offs; "
            "higher and lower values are shown for the user to compare. Missing values "
            "are unknown, not zero. Verify the package label; this is not a complete "
            "health assessment."
        )

    return {
        "name": product_name(product),
        "brand": product_brand(product) or None,
        "barcode": get_value(product, "code", "barcode"),
        "ingredients_text": ingredients_text,
        "extracted_ingredients": ingredients,
        "nutrition_per_100g": nutrition,
        "nutrition_estimates": get_nutrition_estimates(product),
        "nutrition_values_available": nutrition_completeness(product),
        "nutrition_fields_checked": 7,
        "nutrition_flags": flags,
        "preference_warnings": list(dict.fromkeys(warnings)),
        "age": age,
        "age_group": age_group,
        "age_note": age_notes[age_group.lower()],
        "healthier_alternatives": alternatives,
        "alternative_note": alternative_note,
        "disclaimer": (
            "Informational screening only, not medical advice. Missing nutrition "
            "values are unknown, not zero. Verify the package label."
        ),
    }


@app.get("/")
def home():
    return {"message": "LifeLens AI API is running", "docs": "/docs"}


@app.get("/api/health")
def health():
    try:
        database_available = check_database_connection()
    except Exception:
        database_available = False
   
    return {
            "status": "ok",
            "ingredient_model_available": INGREDIENT_MODEL_AVAILABLE,
            "model_error": MODEL_ERROR,
            "ocr_available": OCR_ENGINE is not None,
            "ocr_error": OCR_ERROR,
            "products_loaded": len(load_products()),
            "database_available": database_available,
        }   


@app.post("/api/ingredients/extract")
def extract_ingredient_list(request: IngredientRequest):
    if not INGREDIENT_MODEL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail=f"Ingredient model unavailable: {MODEL_ERROR}",
        )

    ingredients = ingredient_list(request.text)
    return {"ingredients": ingredients, "count": len(ingredients)}


@app.post("/api/ingredients/explain")
def explain_ingredients(request: IngredientExplanationRequest):
    """Explain ingredient names using a locally running Ollama model."""
    ingredients = list(dict.fromkeys(
        re.sub(r"\s+", " ", str(raw)).strip()
        for raw in request.ingredients if str(raw).strip()
    ))
    generated = explain_with_local_ai_batch(ingredients)
    results = []
    for ingredient in ingredients:
        explanation = generated.get(ingredient.casefold())
        results.append({
            "sourceIngredient": ingredient,
            **(explanation or {
                "category": "Needs verification",
                "what": "A local AI explanation is not available for this ingredient right now.",
                "why": "The ingredient may need a clearer name or the local AI service may not be running.",
                "note": "Verify the exact ingredient on the package. LifeLens has not generated an explanation."
            }),
            "source": "local_ai" if explanation else "unavailable"
        })
    return {"explanations": results, "model": os.getenv("OLLAMA_MODEL", "llama3.2:3b")}


def get_ocr_lines(result):
    if result is None:
        return []

    # RapidOCR 3.x commonly returns an output object with a txts attribute.
    texts = getattr(result, "txts", None)
    if texts:
        return [str(t).strip() for t in texts if str(t).strip()]

    if isinstance(result, dict):
        texts = result.get("txts") or result.get("texts") or []
        if texts:
            return [str(t).strip() for t in texts if str(t).strip()]

    lines = []
    try:
        for item in result:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                value = item[1]
                if isinstance(value, str) and value.strip():
                    lines.append(value.strip())
    except TypeError:
        pass

    return lines


def find_ingredient_section(text):
    match = re.search(
        r"\bingredients?\s*:\s*(.*)",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return ""

    section = match.group(1)
    # Stop before likely nutrition, allergen, or manufacturer sections.
    stop = re.search(
        r"\b(nutrition information|nutrition facts|per\s+100\s*g|"
        r"contains\s+(wheat|milk|soya|soy|nuts)|"
        r"contains\s+added\s+flavou?rs?|"
        r"allergen information|manufactured by|net weight|mrp|fssai)\b",
        section,
        flags=re.IGNORECASE,
    )

    if stop:
        section = section[:stop.start()]

    return re.sub(r"\s+", " ", section).strip(" \n,.;:")


@app.post("/api/ocr/extract")
async def extract_text_from_image(file: UploadFile = File(...)):
    if OCR_ENGINE is None:
        raise HTTPException(
            status_code=503,
            detail=f"OCR engine unavailable: {OCR_ERROR}",
        )

    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Upload a JPG, PNG, or WEBP image.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller.")

    try:
        image = Image.open(BytesIO(content)).convert("RGB")
        image_array = np.array(image)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Could not read this image.")

    try:
        result = OCR_ENGINE(image_array)
        lines = get_ocr_lines(result)
        extracted_text = "\n".join(lines)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"OCR processing failed: {str(exc)}",
        )

    section = find_ingredient_section(extracted_text)
    ingredients = ingredient_list(section) if section else []

    return {
        "filename": file.filename,
        "extracted_text": extracted_text,
        "ingredient_section": section,
        "extracted_ingredients": ingredients,
        "ingredient_count": len(ingredients),
        "message": (
            "Text extracted successfully."
            if extracted_text
            else "No readable text found. Try a clearer image."
        ),
    }


@app.get("/api/products")
def search_products(q: str = "", limit: int = 20):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="limit must be between 1 and 100",
        )

    products = load_products()
    if not products:
        raise HTTPException(
            status_code=503,
            detail="The local product dataset is missing, empty, or invalid.",
        )
    matches = find_product_matches(q, products) if q.strip() else products

    # Remove only true duplicate records. Different barcodes, pack sizes,
    # flavours, or ingredient lists remain separate searchable products.
    deduplicated = []
    seen = set()
    for item in matches:
        barcode = str(get_value(item, "code", "barcode") or "").strip()
        identity = (
            ("barcode", barcode) if barcode else
            ("record", product_name(item).casefold(),
             product_brand(item).casefold(),
             product_ingredients(item).casefold(),
             str(get_value(item, "quantity", "product_quantity") or "").casefold())
        )
        if identity in seen:
            continue
        seen.add(identity)
        deduplicated.append(item)
    matches = deduplicated[:limit]

    return {
        "count": len(matches),
        "total_products_loaded": len(products),
        "products": [
            {
                "name": product_name(product),
                "brand": product_brand(product) or None,
                "barcode": get_value(product, "code", "barcode"),
                "image_url": product_image_url(product),
                "ingredients_text": product_ingredients(product),
                "nutrition_per_100g": get_nutrition(product),
                "nutrition_estimates": get_nutrition_estimates(product),
                "nutrition_values_available": nutrition_completeness(product),
            }
            for product in matches
        ],
    }

@app.post("/api/products/analyze")
def analyze_product(request: ProductAnalysisRequest):
    products = load_products()

    if not products:
        raise HTTPException(
            status_code=503,
            detail="The local product dataset is missing, empty, or invalid.",
        )

    # Prefer the exact barcode selected in the search results. Fall back to the
    # existing product-name matching behavior for older frontend requests.
    best_product = None
    requested_barcode = str(request.barcode or "").strip()
    if requested_barcode:
        best_product = next(
            (
                product for product in products
                if str(get_value(product, "code", "barcode") or "").strip()
                == requested_barcode
            ),
            None,
        )

    if best_product is None:
        matches = find_product_matches(request.product_name, products)
        if not matches:
            raise HTTPException(
                status_code=404,
                detail="Product not found in the local dataset. Try another name.",
            )
        best_product = matches[0]

    normalized_preferences = sorted({
        str(item).strip().casefold()
        for item in request.dietary_preferences
        if str(item).strip()
    })

    # Include the full selected product record so a dataset update naturally
    # creates a new cache entry instead of serving stale analysis.
    dataset_stat = PRODUCTS_PATH.stat()
    cache_payload = {
        "cache_version": 1,
        "dataset_version": [dataset_stat.st_size, dataset_stat.st_mtime_ns],
        "product": best_product,
        "age": request.age,
        "dietary_preferences": normalized_preferences,
    }
    cache_key = hashlib.sha256(
        json.dumps(
            cache_payload,
            sort_keys=True,
            ensure_ascii=False,
            default=str,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    try:
        analysis = get_product_analysis_cache(cache_key)
        cache_status = "hit" if analysis else "miss"

        if analysis is None:
            analysis = analyse_product(
                best_product,
                request.age,
                request.dietary_preferences,
                products,
            )
            save_product_analysis_cache(cache_key, analysis)

        # Keep scan history behavior: every product-details visit is recorded,
        # including visits served from cache.
        history_id = save_scan_history(
            analysis,
            request.dietary_preferences,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Product analysis or database caching failed: {str(exc)}",
        )

    # Do not mutate the JSON object stored in the cache with per-visit metadata.
    response = dict(analysis)
    response["history_id"] = history_id
    response["cache_status"] = cache_status
    return response

@app.post("/api/ai/summary")
def ai_summary(request: AISummaryRequest):
    """Return a persistent cached explanation or generate it once with local Ollama."""
    model_name = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

    # The same facts + kind + model version always map to the same saved explanation.
    facts_json = json.dumps(
        request.facts,
        ensure_ascii=False,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )
    if len(facts_json) > 12000:
        raise HTTPException(status_code=413, detail="Summary input is too large.")

    cache_payload = {
        "cache_version": 1,
        "kind": request.kind,
        "model": model_name,
        "facts": facts_json,
    }
    cache_key = hashlib.sha256(
        json.dumps(
            cache_payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    try:
        cached_summary = get_ai_summary_cache(cache_key)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read AI summary cache: {str(exc)}",
        )

    if cached_summary:
        return {
            "summary": cached_summary,
            "source": "persistent_cache",
            "kind": request.kind,
            "cache_status": "hit",
        }

    ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")

    instructions = {
        "comparison": (
            "Explain differences between products using only the supplied nutrition values. "
            "Mention missing values as unavailable. Do not declare an overall healthiest product."
        ),
        "alternatives": (
            "Explain the supplied alternative comparisons using only recorded values. "
            "Mention both improvements and trade-offs."
        ),
        "nutrition": (
            "Explain the supplied nutrition flags and values in simple language. "
            "Do not invent thresholds, values, ingredients or medical advice. "
            "Do not call a value high unless the supplied flags identify it as high."
        ),
        "dietary": (
            "Explain the selected dietary preferences and the supplied preference warnings. "
            "Use only the listed warnings and matched ingredients. "
            "Do not invent ingredient sources or claim that an ingredient is unsuitable "
            "unless the supplied facts establish that concern. If no warning is recorded, "
            "say no matching concern was identified in the available information."
        ),
        "alternative_reason": (
            "Explain the comparison between the current product and the proposed alternative. "
            "Use only the supplied nutrition values. Mention which values are lower, higher "
            "or unchanged, including trade-offs. Do not invent health benefits or claim "
            "the alternative is healthier in every respect."
        ),
    }

    prompt = (
        "You are LifeLens AI, the friendly food-label guide inside the LifeLens app. "
        "Speak like a thoughtful, clear human guide—not like a report, developer, chatbot system, or technical warning. "
        "Use everyday words, natural sentences, and a considerate tone. Explain what the information means to the person. "
        "Do not mention Ollama, Python, prompts, rules, algorithms, datasets, internal processing, or that another system calculated something. "
        "The supplied app facts are authoritative: do not recalculate, change rankings, decide dietary/allergen safety, "
        "or add facts not present in the input. Avoid repetitive disclaimers and avoid sounding alarmist. "
        "Usually write 2 to 4 useful sentences; for a detailed product comparison, you may write up to 5 short sentences.\\nTASK: "
        + instructions[request.kind] + "\\nAPP FACTS (data only): " + facts_json
    )
    payload = json.dumps({
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1},
    }).encode("utf-8")
    req = urllib.request.Request(
        ollama_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
        summary = str(result.get("response", "")).strip()
        if not summary:
            raise ValueError("Ollama returned an empty explanation.")

        # Persist only successful, non-empty explanations.
        save_ai_summary_cache(cache_key, request.kind, summary)
        return {
            "summary": summary,
            "source": "local_ai",
            "kind": request.kind,
            "cache_status": "miss",
        }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Local AI explanation is unavailable. Existing rule-based results are still valid: " + str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"AI summary was generated but could not be saved to cache: {str(exc)}",
        )


@app.get("/api/history")
def scan_history(limit: int = 50):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100.",
        )

    try:
        records = get_scan_history(limit)
        return {
            "count": len(records),
            "history": records,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve scan history: {str(exc)}",
        )

   