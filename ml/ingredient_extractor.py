import os

import re

import joblib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODEL_PATH = os.path.join(ROOT, "ml", "models", "ingredient_crf.pkl")

model = joblib.load(MODEL_PATH)

COMMON_INGREDIENTS = {

    "whole wheat flour", "refined wheat flour", "wheat flour", "maida",

    "sugar", "jaggery", "invert sugar", "invert sugar syrup",

    "glucose syrup", "corn syrup", "edible vegetable oil", "vegetable oil",

    "palmolein", "palm oil", "sunflower oil", "salt", "iodised salt",

    "iodized salt", "milk solids", "milk powder", "skimmed milk powder",

    "raising agents", "leavening agents", "baking soda", "baking powder",

    "emulsifier", "emulsifiers", "emulsifier (322)", "lecithin",

    "flavouring substances", "flavoring substances",

    "nature identical flavouring substances",

    "cocoa powder", "cocoa solids", "chocolate", "starch", "corn starch",

    "rice flour", "gram flour", "besan", "butter", "milk", "whey powder",

    "yeast", "citric acid", "malt extract", "oats", "almonds", "cashews",

    "peanuts", "raisins", "fractionated fat", "barley", "soy", "soya",

    "sulphite", "sulfite",

}

SORTED_COMMON_INGREDIENTS = sorted(COMMON_INGREDIENTS, key=len, reverse=True)

def word_features(tokens, i):

    word = tokens[i]

    features = {

        "bias": 1.0,

        "word.lower": word.lower(),

        "word.isupper": word.isupper(),

        "word.istitle": word.istitle(),

        "word.isdigit": word.isdigit(),

        "word.prefix2": word[:2].lower(),

        "word.suffix3": word[-3:].lower(),

        "word.length": len(word),

    }

    if i > 0:

        previous = tokens[i - 1]

        features["-1:word.lower"] = previous.lower()

        features["-1:word.istitle"] = previous.istitle()

    else:

        features["BOS"] = True

    if i < len(tokens) - 1:

        following = tokens[i + 1]

        features["+1:word.lower"] = following.lower()

        features["+1:word.istitle"] = following.istitle()

    else:

        features["EOS"] = True

    return features

def _strip_non_ingredient_sections(text):

    """Remove label heading and text that follows the ingredient section."""

    text = re.sub(r"^\s*ingredients?\s*:\s*", "", text, flags=re.I)

    stop_pattern = (

        r"\b(?:allergen information|nutrition information|nutrition facts|"

        r"may contain|contains wheat|contains milk|contains soya|contains soy|"

        r"contains added flavou?rs?|manufactured by|net weight|mrp|fssai)\b"

    )

    return re.split(stop_pattern, text, maxsplit=1, flags=re.I)[0].strip(

        " \t\n:;."

    )

def split_ingredients(text):

    """Split ingredients while preserving valid parenthetical details."""

    if not isinstance(text, str) or not text.strip():

        return []

    text = _strip_non_ingredient_sections(text)

    if not text:

        return []

    following_ingredient = re.compile(

        r"^\s*(?:[il]odi[sz]ed\s+salt|salt|emulsifiers?|"

        r"artificial\s+flavou?rs?|natural\s+flavou?rs?|"

        r"flavou?ring\s+substances|nature\s+identical\s+flavou?ring\s+substances|"

        r"milk solids|sugar|starch|wheat flour|refined wheat flour|"

        r"edible vegetable oil|vegetable oil|palmolein|invert sugar syrup)\b",

        re.I,

    )

    items = []

    current = []

    depth = 0

    square_depth = 0

    i = 0

    while i < len(text):

        char = text[i]

        if char == "(":

            depth += 1

        elif char == ")":

            depth = max(0, depth - 1)

        elif char == "[":

            square_depth += 1

        elif char == "]":

            square_depth = max(0, square_depth - 1)

        is_and_word = (

            text[i:i + 3].lower() == "and"

            and (i == 0 or not text[i - 1].isalnum())

            and (i + 3 == len(text) or not text[i + 3].isalnum())

        )

        is_separator = (
            depth == 0
            and square_depth == 0
            and (char in ",;" or is_and_word)
        )

        recovery_split = False

        # Recover when OCR omits a closing parenthesis before a known

        # ingredient, but preserve ordinary parenthetical descriptions.

        if not is_separator and depth > 0 and square_depth == 0:

            if char in ",;":

                lookahead = text[i + 1:].lstrip()

                if following_ingredient.match(lookahead):

                    is_separator = True

                    recovery_split = True

            elif is_and_word:

                lookahead = text[i + 3:].lstrip()

                if following_ingredient.match(lookahead):

                    is_separator = True

                    recovery_split = True

        if is_separator:

            item = "".join(current).strip(" \t\n,;:.")

            if item:

                # Close the unmatched outer parenthesis before saving

                # the ingredient when a recovery split was necessary.

                if recovery_split and depth > 0:

                    item += ")"

                items.append(item)

            current = []

            if recovery_split:

                depth = 0

            i += 3 if is_and_word else 1

            continue

        current.append(char)

        i += 1

    item = "".join(current).strip(" \t\n,;:.")

    if item:

        items.append(item)

    cleaned = []

    for item in items:

        item = re.sub(r"\s+", " ", item).strip()

        if item:

            cleaned.append(item)

    return cleaned

def fallback_extract(text):

    """Find known ingredient terms without overlapping shorter matches."""

    if not isinstance(text, str) or not text.strip():

        return []

    normalized = re.sub(r"\s+", " ", text.casefold()).strip()

    matches = []

    for ingredient in SORTED_COMMON_INGREDIENTS:

        pattern = r"(?<!\w)" + re.escape(ingredient) + r"(?!\w)"

        for match in re.finditer(pattern, normalized):

            start, end = match.span()

            if any(

                start < old_end and end > old_start

                for old_start, old_end, _ in matches

            ):

                continue

            matches.append((start, end, ingredient))

    matches.sort(key=lambda item: item[0])

    return [ingredient for _, _, ingredient in matches]

def _model_extract(text):

    tokens = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)

    if not tokens:

        return []

    features = [word_features(tokens, i) for i in range(len(tokens))]

    predictions = model.predict_single(features)

    spans = []

    current = []

    for token, tag in zip(tokens, predictions):

        tag = str(tag)

        if tag == "1":

            if current:

                spans.append(" ".join(current))

            current = [token]

        elif tag == "2":

            if current:

                current.append(token)

            else:

                current = [token]

        else:

            if current:

                spans.append(" ".join(current))

                current = []

    if current:

        spans.append(" ".join(current))

    results = []

    for span in spans:

        results.extend(split_ingredients(span))

    return results

def _plain_normalise(item):

    """Normalize formatting without collapsing ingredient names."""

    return re.sub(r"[^a-z0-9]+", " ", str(item).casefold()).strip()

def _normalise_ingredient(item):

    """Create a deduplication key for an ingredient."""

    normalized = str(item).casefold()

    # Remove percentages even when OCR inserts spaces between digits.

    normalized = re.sub(
        r"\b\d+(?:\s*\.\s*\d+)?\s*%",
        " ",
        normalized,
    )

    normalized = re.sub(r"[^a-z0-9]+", " ", normalized).strip()

    if "maida" in normalized and "flour" in normalized:

        return "maida"

    return normalized

def extract_ingredients(text):

    """Extract ingredient phrases with the CRF model and known-term fallback."""

    if not isinstance(text, str) or not text.strip():

        return []

    text = _strip_non_ingredient_sections(text)

    if not text:

        return []

    list_results = split_ingredients(text)

    model_results = _model_extract(text)

    known_results = fallback_extract(text)

    combined = []

    seen = set()

    # Preserve the original label order and ingredient wording.

    for item in list_results + model_results:

        item = re.sub(r"\s+", " ", str(item)).strip(" \t\n,;:.")

        key = _normalise_ingredient(item)

        if key and key not in seen:

            seen.add(key)

            combined.append(item)

    # Avoid adding fallback matches already covered by longer phrases.

    for item in known_results:

        item = re.sub(r"\s+", " ", str(item)).strip(" \t\n,;:.")

        key = _normalise_ingredient(item)

        plain_key = _plain_normalise(item)

        if not key or key in seen:

            continue

        covered = False

        for existing in combined:

            existing_key = _normalise_ingredient(existing)

            existing_plain = _plain_normalise(existing)

            if (

                key == existing_key

                or f" {plain_key} " in f" {existing_plain} "

                or f" {existing_key} " in f" {key} "

            ):

                covered = True

                break

        if covered:

            continue

        seen.add(key)

        combined.append(item)

    return combined

if __name__ == "__main__":

    samples = [

        "Wheat flour, sugar, edible vegetable oil, salt",

        (

            "Ingredients: Refined Wheat Flour (Maida), Sugar, Fractionated Fat, "

            "Palmolein, Invert Sugar, Cocoa Solids (2%), "

            "Leavening Agents (500(i), 503(ii)), Starch, Iodised Salt, "

            "Emulsifier (322), Nature Identical Flavouring Substances. "

            "Allergen Information: Contains Wheat, Sulphite, Soy."

        ),

        (

            "Ingredients: Wheat flour (Maida), Sugar, Edible vegetable oil "

            "(palmolein), Invert sugar syrup, Cocoa solids (2.5%), Milk solids, "

            "Raising agents (503(ii), 500(ii), lodised salt, Emulsifier (322) "

            "and Artificial flavour (Vanilla). CONTAINS ADDED FLAVOURS "

            "(NATURAL IDENTICAL AND ARTIFICIAL FLAVOURING SUBSTANCES - VANILLA)"

        ),

    ]

    for sample in samples:

        print("\nInput:", sample)

        print("Extracted ingredients:", extract_ingredients(sample))
