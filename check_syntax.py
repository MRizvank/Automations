import os
import py_compile
import sys

def check_syntax(directory):
    errors = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    py_compile.compile(file_path, doraise=True)
                except py_compile.PyCompileError as e:
                    errors.append((file_path, str(e)))
                except SyntaxError as e:
                    errors.append((file_path, str(e)))
                except Exception as e:
                    errors.append((file_path, str(e)))
    return errors

if __name__ == "__main__":
    search_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    syntax_errors = check_syntax(search_dir)
    if syntax_errors:
        for path, err in syntax_errors:
            print(f"--- ERROR in {path} ---")
            print(err)
            print("-" * 50)
        sys.exit(1)
    else:
        print("No syntax errors found in Python files.")
