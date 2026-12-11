import re

from ingredient_extractor import extract_ingredients, split_ingredients


def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def test_extracts_basic_ingredients():
    text = "Wheat flour, sugar, vegetable oil, cocoa powder, milk solids and salt"

    ingredients = extract_ingredients(text)
    normalized = [normalize(item) for item in ingredients]

    for expected in [
        "wheat flour",
        "sugar",
        "vegetable oil",
        "cocoa powder",
        "milk solids",
        "salt",
    ]:
        assert expected in normalized


def test_removes_duplicate_wheat_flour_and_maida():
    text = (
        "Refined Wheat Flour (Maida) (73%), "
        "Sugar, Wheat Flour ( Maida ) ( 73 % )"
    )

    ingredients = extract_ingredients(text)
    maida_entries = [
        item for item in ingredients if "maida" in normalize(item)
    ]

    assert len(maida_entries) == 1


def test_splits_malformed_ingredient_boundaries():
    text = (
        "Raising agents (503(ii), 500(ii), "
        "lodised salt, Emulsifier (322) and "
        "Artificial flavour (Vanilla)"
    )

    ingredients = split_ingredients(text)
    normalized = [normalize(item) for item in ingredients]

    assert any("raising agents" in item for item in normalized)
    assert any("salt" in item for item in normalized)
    assert any("emulsifier" in item for item in normalized)
    assert any("artificial flavour" in item for item in normalized)


def test_empty_input_returns_empty_list():
    assert extract_ingredients("") == []
    assert extract_ingredients("   ") == []
    
def test_removes_duplicate_cocoa_solids_with_spacing():
    text = "Cocoa solids (2.5%), Cocoa solids ( 2 . 5 % )"

    ingredients = extract_ingredients(text)
    cocoa_entries = [
        item for item in ingredients
        if "cocoa solids" in normalize(item)
    ]

    assert len(cocoa_entries) == 1
def test_preserves_commas_inside_square_brackets():
    from ml.ingredient_extractor import split_ingredients

    result = split_ingredients(
        "Wheat flour, Raising agents [INS 503(ii), 500(ii)], Sugar"
    )

    assert result == [
        "Wheat flour",
        "Raising agents [INS 503(ii), 500(ii)]",
        "Sugar",
    ]