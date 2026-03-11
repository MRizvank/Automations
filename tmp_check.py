import json

with open("docs_agent/output/nestjs/structured_docs.json", "r") as f:
    data = json.load(f)

print(f"Total docs extracted: {len(data)}")
print()
for i, doc in enumerate(data):
    title = doc.get("title", "??")
    endpoints = len(doc.get("endpoints", []))
    source = doc.get("source_file", "??")
    print(f"  {i+1}. {title}")
    print(f"     Endpoints: {endpoints} | Source: {source}")
    print()
