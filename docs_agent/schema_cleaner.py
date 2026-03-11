
# schema_cleaner.py

import json


def normalize_endpoint(endpoint):
    endpoint["method"] = endpoint["method"].upper()
    endpoint["path"] = endpoint["path"].strip()

    endpoint.setdefault("description", "")
    endpoint.setdefault("headers", [])
    endpoint.setdefault("request_example", {})
    endpoint.setdefault("response_example", {})

    return endpoint


def deduplicate_endpoints(endpoints):
    seen = set()
    cleaned = []

    for ep in endpoints:
        key = f"{ep['method']}:{ep['path']}"

        if key not in seen:
            seen.add(key)
            cleaned.append(normalize_endpoint(ep))

    return cleaned