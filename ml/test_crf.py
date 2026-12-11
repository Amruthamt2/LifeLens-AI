
import os
import re
import joblib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT, "ml", "models", "ingredient_crf.pkl")

model = joblib.load(MODEL_PATH)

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

text = (
    "Ingredients: wheat flour, sugar, vegetable oil, "
    "cocoa powder, milk solids and salt."
)

tokens = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
predictions = model.predict_single(
    [word_features(tokens, i) for i in range(len(tokens))]
)

print("Input:", text)
print("\nToken predictions:")

for token, tag in zip(tokens, predictions):
    print(f"{token:15} {tag}")

ingredients = [
    token for token, tag in zip(tokens, predictions)
    if tag in ("1", "2")
]

print("\nPredicted ingredient tokens:", ingredients)
