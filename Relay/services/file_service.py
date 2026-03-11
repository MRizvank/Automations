import os
from core.logger import log

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def safe_path(path):
    abs_path = os.path.abspath(os.path.join(ROOT_DIR, path))
    if not abs_path.startswith(ROOT_DIR):
        raise Exception("Access outside root folder denied.")
    return abs_path

def read_file(path):
    path = safe_path(path)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def write_file(path, content):
    path = safe_path(path)
    # Ensure dir exists
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    log(f"File written: {os.path.relpath(path, ROOT_DIR)}")
    return True

def delete_file(path):
    path = safe_path(path)
    if os.path.exists(path):
        os.remove(path)
        log(f"File deleted: {os.path.relpath(path, ROOT_DIR)}")
        return True
    return False
