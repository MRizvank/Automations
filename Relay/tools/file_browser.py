import os

def list_files(directory="."):
    """Lists files in a directory."""
    try:
        items = os.listdir(directory)
        result = []
        for item in items:
            path = os.path.join(directory, item)
            is_dir = os.path.isdir(path)
            result.append({
                "name": item,
                "type": "directory" if is_dir else "file",
                "size": os.path.getsize(path) if not is_dir else None
            })
        return {"items": result}
    except Exception as e:
        return {"error": str(e)}

def read_file(path):
    """Reads content of a file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content}
    except Exception as e:
        return {"error": str(e)}

def search_files(query, directory="."):
    """Basic string search in files."""
    results = []
    try:
        for root, dirs, files in os.walk(directory):
            if ".git" in root or "__pycache__" in root:
                continue
            for file in files:
                if file.endswith((".py", ".txt", ".md", ".json", ".bat")):
                    path = os.path.join(root, file)
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            if query.lower() in f.read().lower():
                                results.append(path)
                    except:
                        continue
        return {"matches": results}
    except Exception as e:
        return {"error": str(e)}
