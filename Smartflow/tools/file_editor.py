# tools/file_editor.py

import os

ALLOWED_DIR = "Relay"


def modify_file(path, content):

    if not path.startswith(ALLOWED_DIR):
        return {"error": "Unauthorized path"}

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return {"status": "File updated"}

    except Exception as e:
        return {"error": str(e)}