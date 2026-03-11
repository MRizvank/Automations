# parser.py

import os
import re
import json

RAW_DIR = "output/raw"
OUTPUT_FILE = "output/structured.json"

endpoint_pattern = re.compile(
    r"(GET|POST|PUT|DELETE|PATCH|OPTIONS)\s+(/[a-zA-Z0-9_\-/{}/:]*)"
)

structured = []

for file in os.listdir(RAW_DIR):
    if not file.endswith(".html"):
        continue

    path = os.path.join(RAW_DIR, file)

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    for match in endpoint_pattern.finditer(content):
        method, endpoint = match.groups()

        structured.append({
            "method": method,
            "endpoint": endpoint,
            "source": file
        })

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(structured, f, indent=2)

print("Structured documentation saved.")