import os
from core.logger import log

ROOT_DIR = os.getcwd()

def safe_path(path):
    abs_path = os.path.abspath(path)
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

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    log(f"File written: {path}")
    return True


def delete_file(path):
    path = safe_path(path)

    if os.path.exists(path):
        os.remove(path)
        log(f"File deleted: {path}")
        return True

    return False