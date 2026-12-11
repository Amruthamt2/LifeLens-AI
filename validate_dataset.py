
import gzip
import json
import re
import os

folder = r"C:\Users\Admin\Desktop\LifeLens-AI\data\raw\ingredient_detection"

files = [
    "ingredient_detection_dataset_train.jsonl.gz",
    "ingredient_detection_dataset_test.jsonl.gz",
]

for name in files:
    path = os.path.join(folder, name)
    total = 0
    span_count_mismatches = 0
    offset_mismatches = 0

    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            spans = re.findall(
                r"<b>(.*?)</b>", record["marked_text"], re.S
            )
            total += 1

            if len(spans) != len(record["offsets"]):
                span_count_mismatches += 1
                continue

            for (start, end), span in zip(record["offsets"], spans):
                if record["text"][start:end] != span:
                    offset_mismatches += 1
                if record["text"][start:end] != span:
                    offset_mismatches += 1
    if offset_mismatches <= 5:
        print("Mismatch:", record.get("meta", {}).get("id"))
        print("Offset text:", repr(record["text"][start:end]))
        print("Marked text:", repr(span))

    print("\nFile:", name)
    print("Records:", total)
    print("Span count mismatches:", span_count_mismatches)
    print("Offset mismatches:", offset_mismatches)
