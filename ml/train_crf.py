
import gzip
import json
import os
import sys

import sklearn_crfsuite
from sklearn_crfsuite import metrics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data", "raw", "ingredient_detection")
MODEL_DIR = os.path.join(ROOT, "ml", "models")

TRAIN_FILE = os.path.join(
    DATA_DIR, "ingredient_detection_dataset_train.jsonl.gz"
)
TEST_FILE = os.path.join(
    DATA_DIR, "ingredient_detection_dataset_test.jsonl.gz"
)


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
        features.update({
            "-1:word.lower": previous.lower(),
            "-1:word.istitle": previous.istitle(),
        })
    else:
        features["BOS"] = True

    if i < len(tokens) - 1:
        following = tokens[i + 1]
        features.update({
            "+1:word.lower": following.lower(),
            "+1:word.istitle": following.istitle(),
        })
    else:
        features["EOS"] = True

    return features


def load_dataset(path):
    X, y = [], []

    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            record = json.loads(line)
            tokens = record["tokens"]
            tags = record["ner_tags"]

            if len(tokens) != len(tags):
                raise ValueError(
                    f"Token/tag mismatch at line {line_number}"
                )

            X.append([
                word_features(tokens, i)
                for i in range(len(tokens))
            ])
            y.append([str(tag) for tag in tags])

    return X, y


def main():
    print("Loading training dataset...")
    X_train, y_train = load_dataset(TRAIN_FILE)

    print("Loading test dataset...")
    X_test, y_test = load_dataset(TEST_FILE)

    print("Training records:", len(X_train))
    print("Test records:", len(X_test))

    model = sklearn_crfsuite.CRF(
        algorithm="lbfgs",
        c1=0.1,
        c2=0.1,
        max_iterations=100,
        all_possible_transitions=True,
    )

    print("Training CRF model...")
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    print("\nEvaluation:")
    print(metrics.flat_classification_report(
        y_test,
        predictions,
        labels=["0", "1", "2"],
        digits=4,
        zero_division=0,
    ))

    os.makedirs(MODEL_DIR, exist_ok=True)
    model_path = os.path.join(MODEL_DIR, "ingredient_crf.pkl")

    import joblib
    joblib.dump(model, model_path)

    print("\nModel saved to:", model_path)


if __name__ == "__main__":
    main()
