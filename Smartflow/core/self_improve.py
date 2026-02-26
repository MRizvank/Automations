import subprocess
import os

def apply_code_patch(file_path, new_code):
    backup_path = file_path + ".backup"

    # Backup original
    if os.path.exists(file_path):
        os.rename(file_path, backup_path)

    # Write new code
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(new_code)

    # Validate syntax
    try:
        subprocess.check_output(["python", "-m", "py_compile", file_path])
        return True
    except subprocess.CalledProcessError:
        # Restore backup
        os.remove(file_path)
        os.rename(backup_path, file_path)
        return False