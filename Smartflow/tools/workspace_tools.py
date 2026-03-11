# tools/workspace_tools.py
# 🏗️ Agent Development Workspace Tools
# Full CRUD + Test + Evaluate + Promote capabilities for agents working in ./teams/

import os
import sys
import json
import time
import shutil
import subprocess
import difflib
from pathlib import Path
from core.logger import log
from tools.web_tools import web_search, web_get_content, web_deep_research, get_search_history, clear_search_history

# ==========================================
# WORKSPACE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BASE_DIR / "teams"
FEATURES_DIR = WORKSPACE_DIR / "features"
TESTS_DIR = WORKSPACE_DIR / "tests"
STAGING_DIR = WORKSPACE_DIR / "staging"
LOGS_DIR = WORKSPACE_DIR / "logs"
BUILDS_DIR = WORKSPACE_DIR / "builds"

# Directories agents can promote code INTO (from workspace)
PROMOTABLE_TARGETS = {
    "core": BASE_DIR / "core",
    "services": BASE_DIR / "services",
    "tools": BASE_DIR / "tools",
    "agents": BASE_DIR / "agents",
    "jobs": BASE_DIR / "jobs",
    "workflows": BASE_DIR / "workflows",
    "scripts": BASE_DIR / "scripts",
}

# ==========================================
# WORKSPACE INITIALIZATION
# ==========================================

def init_workspace():
    """Initialize the development workspace directory structure.
    Creates all necessary subdirectories for agent development work.
    """
    dirs = [WORKSPACE_DIR, FEATURES_DIR, TESTS_DIR, STAGING_DIR, LOGS_DIR, BUILDS_DIR]
    created = []
    for d in dirs:
        if not d.exists():
            d.makedirs(parents=True, exist_ok=True) if hasattr(d, 'makedirs') else os.makedirs(d, exist_ok=True)
            created.append(str(d.relative_to(BASE_DIR)))

    # Create workspace README if it doesn't exist
    readme_path = WORKSPACE_DIR / "README.md"
    if not readme_path.exists():
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(
                "# 🏗️ Agent Development Workspace\n\n"
                "This is the **sandbox/staging area** for the Multi-Agent System.\n\n"
                "## Directory Structure\n"
                "- `features/` — New feature modules being developed\n"
                "- `tests/` — Test scripts written by agents\n"
                "- `staging/` — Code ready for review & promotion to main\n"
                "- `logs/` — Build & test logs\n"
                "- `builds/` — Build artifacts and reports\n\n"
                "## Workflow\n"
                "1. **Develop** → Write code in `features/`\n"
                "2. **Test** → Write & run tests in `tests/`\n"
                "3. **Stage** → Move passing code to `staging/`\n"
                "4. **Review** → Critic agent reviews staged code\n"
                "5. **Promote** → Move approved code to `core/`, `services/`, etc.\n\n"
                "Agents have **full CRUD access** within this workspace.\n"
            )
        created.append("teams/README.md")

    log(f"🏗️ Workspace initialized. Created: {created if created else 'all dirs exist'}")
    return {"status": "ok", "created": created, "workspace": str(WORKSPACE_DIR)}


# Ensure workspace exists on import
for _d in [WORKSPACE_DIR, FEATURES_DIR, TESTS_DIR, STAGING_DIR, LOGS_DIR, BUILDS_DIR]:
    os.makedirs(_d, exist_ok=True)


# ==========================================
# FILE OPERATIONS (CRUD)
# ==========================================

def workspace_create_file(path, content, overwrite=False):
    """Create a new file inside the workspace using atomic write.

    Args:
        path: Relative path from the workspace root (e.g. 'features/my_module.py')
        content: The file content to write
        overwrite: If True, overwrite existing files

    Returns:
        dict with status or error
    """
    full_path = _resolve_workspace_path(path)
    if isinstance(full_path, dict):
        return full_path

    if full_path.exists() and not overwrite:
        return {"error": f"File already exists: {path}. Use overwrite=True to replace."}

    try:
        os.makedirs(full_path.parent, exist_ok=True)
        # Atomic write pattern
        temp_path = full_path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        if full_path.exists():
            os.remove(full_path)
        os.rename(temp_path, full_path)

        _log_action("create", path, f"Created file ({len(content)} bytes)")
        return {"status": "created", "path": str(full_path), "size": len(content)}
    except Exception as e:
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)
        return {"error": f"Failed to create file: {e}"}


def workspace_read_file(path):
    """Read a file from the workspace.

    Args:
        path: Relative path from the workspace root

    Returns:
        dict with content or error
    """
    full_path = _resolve_workspace_path(path)
    if isinstance(full_path, dict):
        return full_path

    if not full_path.exists():
        return {"error": f"File not found: {path}"}

    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content, "path": str(full_path), "size": len(content)}
    except Exception as e:
        return {"error": f"Failed to read file: {e}"}


def workspace_edit_file(path, old_content, new_content):
    """Edit an existing file in the workspace using atomic search-and-replace."""
    full_path = _resolve_workspace_path(path)
    if isinstance(full_path, dict):
        return full_path

    if not full_path.exists():
        return {"error": f"File not found: {path}"}

    try:
        with open(full_path, "r", encoding="utf-8") as f:
            current = f.read()

        if old_content not in current:
            return {"error": "Target content not found in file. Edit aborted."}

        updated = current.replace(old_content, new_content, 1)

        # Atomic write
        temp_path = full_path.with_suffix(".tmp_edit")
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(updated)
        
        os.remove(full_path)
        os.rename(temp_path, full_path)

        _log_action("edit", path, f"Replaced {len(old_content)} chars with {len(new_content)} chars")
        return {"status": "edited", "path": str(full_path)}
    except Exception as e:
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)
        return {"error": f"Failed to edit file: {e}"}


def workspace_delete_file(path):
    """Delete a file from the workspace.

    Args:
        path: Relative path from the workspace root

    Returns:
        dict with status or error
    """
    full_path = _resolve_workspace_path(path)
    if isinstance(full_path, dict):
        return full_path

    if not full_path.exists():
        return {"error": f"File not found: {path}"}

    try:
        if full_path.is_dir():
            shutil.rmtree(full_path)
            kind = "directory"
        else:
            os.remove(full_path)
            kind = "file"

        _log_action("delete", path, f"Deleted {kind}")
        return {"status": "deleted", "path": str(full_path), "type": kind}
    except Exception as e:
        return {"error": f"Failed to delete: {e}"}


def workspace_list(subdir=""):
    """List files and directories in the workspace.

    Args:
        subdir: Optional subdirectory to list (e.g. 'features')

    Returns:
        dict with items list or error
    """
    target = WORKSPACE_DIR / subdir if subdir else WORKSPACE_DIR
    if not target.exists():
        return {"error": f"Directory not found: {subdir}"}

    try:
        items = []
        for item in sorted(target.iterdir()):
            rel = item.relative_to(WORKSPACE_DIR)
            info = {
                "name": item.name,
                "path": str(rel),
                "type": "directory" if item.is_dir() else "file",
            }
            if item.is_file():
                info["size"] = item.stat().st_size
                info["modified"] = time.ctime(item.stat().st_mtime)
            elif item.is_dir():
                info["children"] = len(list(item.iterdir()))
            items.append(info)

        return {"items": items, "count": len(items), "directory": str(target.relative_to(BASE_DIR))}
    except Exception as e:
        return {"error": f"Failed to list: {e}"}


def workspace_search(query, subdir=""):
    """Search for a string across all files in the workspace.

    Args:
        query: Search string
        subdir: Optional subdirectory to limit search

    Returns:
        dict with matching files and line numbers
    """
    target = WORKSPACE_DIR / subdir if subdir else WORKSPACE_DIR
    results = []

    try:
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", "node_modules")]
            for fname in files:
                if fname.endswith((".py", ".md", ".json", ".txt", ".js", ".yaml", ".yml", ".bat", ".sh")):
                    fpath = os.path.join(root, fname)
                    try:
                        with open(fpath, "r", encoding="utf-8") as f:
                            for lineno, line in enumerate(f, 1):
                                if query.lower() in line.lower():
                                    rel = os.path.relpath(fpath, WORKSPACE_DIR)
                                    results.append({
                                        "file": rel,
                                        "line": lineno,
                                        "content": line.strip()[:200],
                                    })
                    except (UnicodeDecodeError, PermissionError):
                        continue

        return {"matches": results, "count": len(results), "query": query}
    except Exception as e:
        return {"error": f"Search failed: {e}"}


# ==========================================
# CODE EXECUTION & TESTING
# ==========================================

def workspace_run_python(path, args=None, timeout=30):
    """Execute a Python script inside the workspace.

    Args:
        path: Relative path to the .py file within workspace
        args: Optional list of command-line arguments
        timeout: Execution timeout in seconds (default 30)

    Returns:
        dict with stdout, stderr, return_code, and elapsed time
    """
    full_path = _resolve_workspace_path(path)
    if isinstance(full_path, dict):
        return full_path

    if not full_path.exists():
        return {"error": f"Script not found: {path}"}

    if not str(full_path).endswith(".py"):
        return {"error": "Only .py files can be executed"}

    # 🛡️ SECURITY GATE: Static Logic Check (Relay v4.0.3 Enterprise)
    with open(full_path, "r", encoding="utf-8") as f:
        code_content = f.read()

    forbidden = [
        "os.system", "subprocess.run", "subprocess.Popen", "shutil.rmtree", "os.remove", 
        "os.unlink", "os.chmod", "os.chown", "config/", ".env", "eval(", "exec(", 
        "__import__", "pickle.", "marshal.", "builtins."
    ]
    for word in forbidden:
        if word in code_content:
            return {"error": f"🛑 SECURITY REJECTION: Code contains restricted operation '{word}'. Execution blocked."}

    cmd = [sys.executable, str(full_path)]
    if args:
        cmd.extend(args)

    start = time.time()
    try:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(BASE_DIR)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(BASE_DIR),
            env=env,
        )
        elapsed = round(time.time() - start, 2)

        outcome = {
            "stdout": result.stdout[-3000:] if result.stdout else "",
            "stderr": result.stderr[-2000:] if result.stderr else "",
            "return_code": result.returncode,
            "elapsed_s": elapsed,
            "success": result.returncode == 0,
        }

        _log_action("execute", path, f"rc={result.returncode}, {elapsed}s")
        return outcome

    except subprocess.TimeoutExpired:
        _log_action("execute", path, f"TIMEOUT after {timeout}s")
        return {"error": f"Execution timed out after {timeout}s", "success": False}
    except Exception as e:
        return {"error": f"Execution failed: {e}", "success": False}


def workspace_run_tests(test_path="tests", pattern="test_*.py", timeout=60):
    """Run all test files in the workspace tests directory.

    Args:
        test_path: Subdirectory inside workspace containing tests
        pattern: Filename pattern for test files
        timeout: Total timeout for all tests

    Returns:
        dict with per-file results and overall summary
    """
    test_dir = WORKSPACE_DIR / test_path
    if not test_dir.exists():
        return {"error": f"Test directory not found: {test_path}"}

    test_files = sorted(test_dir.glob(pattern))
    if not test_files:
        return {"error": f"No test files matching '{pattern}' found in {test_path}"}

    results = []
    total_pass = 0
    total_fail = 0

    for tf in test_files:
        rel = str(tf.relative_to(WORKSPACE_DIR))
        outcome = workspace_run_python(rel, timeout=timeout)
        passed = outcome.get("success", False)

        if passed:
            total_pass += 1
        else:
            total_fail += 1

        results.append({
            "file": rel,
            "passed": passed,
            "stdout": outcome.get("stdout", "")[:1000],
            "stderr": outcome.get("stderr", "")[:1000],
            "elapsed_s": outcome.get("elapsed_s", 0),
        })

    summary = {
        "total": len(results),
        "passed": total_pass,
        "failed": total_fail,
        "all_passed": total_fail == 0,
        "results": results,
    }

    # Save test report
    report_path = BUILDS_DIR / f"test_report_{time.strftime('%Y%m%d_%H%M%S')}.json"
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
    except Exception:
        pass

    _log_action("test_run", test_path, f"{total_pass}/{len(results)} passed")
    return summary


def workspace_run_inline(code, timeout=15):
    """Execute inline Python code (no file needed).

    Args:
        code: Python code string to execute
        timeout: Timeout in seconds

    Returns:
        dict with stdout, stderr, return code
    """
    import tempfile
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", dir=str(WORKSPACE_DIR),
            delete=False, encoding="utf-8"
        ) as tmp:
            tmp.write(code)
            tmp_path = tmp.name

        # 🛡️ SECURITY GATE: Static Logic Check (Relay v4.0.3 Enterprise)
        forbidden = [
            "os.system", "subprocess.run", "subprocess.Popen", "shutil.rmtree", "os.remove", 
            "os.unlink", "os.chmod", "os.chown", "config/", ".env", "eval(", "exec(", 
            "__import__", "pickle.", "marshal.", "builtins."
        ]
        for word in forbidden:
            if word in code:
                try: os.remove(tmp_path)
                except: pass
                return {"error": f"🛑 SECURITY REJECTION: Inline code contains restricted word '{word}'. Execution blocked."}

        env = os.environ.copy()
        env["PYTHONPATH"] = str(BASE_DIR)

        result = subprocess.run(
            [sys.executable, tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(BASE_DIR),
            env=env,
        )

        os.remove(tmp_path)

        return {
            "stdout": result.stdout[-3000:] if result.stdout else "",
            "stderr": result.stderr[-2000:] if result.stderr else "",
            "return_code": result.returncode,
            "success": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        return {"error": f"Inline execution timed out after {timeout}s", "success": False}
    except Exception as e:
        return {"error": f"Inline execution failed: {e}", "success": False}


# ==========================================
# STAGING & CODE REVIEW
# ==========================================

def workspace_stage(source_path, description=""):
    """Move a developed file to the staging area for review.

    Args:
        source_path: Relative path within workspace (typically from features/)
        description: Brief description of what this code does

    Returns:
        dict with staging status
    """
    src = _resolve_workspace_path(source_path)
    if isinstance(src, dict):
        return src

    if not src.exists():
        return {"error": f"Source not found: {source_path}"}

    # Determine destination
    dest_name = src.name
    dest = STAGING_DIR / dest_name

    try:
        shutil.copy2(str(src), str(dest))

        # Write metadata
        meta = {
            "source": source_path,
            "staged_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "description": description,
            "status": "pending_review",
        }
        meta_path = STAGING_DIR / f"{dest_name}.meta.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        _log_action("stage", source_path, f"Staged to {dest_name}")
        return {"status": "staged", "staged_path": str(dest.relative_to(WORKSPACE_DIR)), "metadata": meta}
    except Exception as e:
        return {"error": f"Staging failed: {e}"}


def workspace_review(staged_file):
    """Get the content and metadata of a staged file for review.

    Args:
        staged_file: Filename in the staging directory

    Returns:
        dict with file content, metadata, and diff info
    """
    staged_path = STAGING_DIR / staged_file
    if not staged_path.exists():
        return {"error": f"Staged file not found: {staged_file}"}

    try:
        with open(staged_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Load metadata
        meta_path = STAGING_DIR / f"{staged_file}.meta.json"
        metadata = {}
        if meta_path.exists():
            with open(meta_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)

        # Try to find the target file for diff comparison
        diff_lines = []
        for target_name, target_dir in PROMOTABLE_TARGETS.items():
            target_file = target_dir / staged_file
            if target_file.exists():
                with open(target_file, "r", encoding="utf-8") as f:
                    original = f.read()
                diff_lines = list(difflib.unified_diff(
                    original.splitlines(keepends=True),
                    content.splitlines(keepends=True),
                    fromfile=f"{target_name}/{staged_file} (current)",
                    tofile=f"staging/{staged_file} (new)",
                ))

        return {
            "file": staged_file,
            "content": content,
            "metadata": metadata,
            "diff": "".join(diff_lines) if diff_lines else "No existing file found for comparison (new file)",
            "size": len(content),
            "lines": content.count("\n") + 1,
        }
    except Exception as e:
        return {"error": f"Review failed: {e}"}


# ==========================================
# PROMOTION TO MAIN CODEBASE
# ==========================================

def workspace_promote(staged_file, target_module, backup=True):
    """Promote a reviewed/approved file from staging into the main codebase.

    Args:
        staged_file: Filename in the staging directory
        target_module: Target module name (e.g. 'core', 'services', 'tools', 'agents')
        backup: Whether to backup the existing file before overwriting

    Returns:
        dict with promotion status, backup path, and instructions
    """
    staged_path = STAGING_DIR / staged_file
    if not staged_path.exists():
        return {"error": f"Staged file not found: {staged_file}"}

    if target_module not in PROMOTABLE_TARGETS:
        return {"error": f"Invalid target: '{target_module}'. Valid targets: {list(PROMOTABLE_TARGETS.keys())}"}

    target_dir = PROMOTABLE_TARGETS[target_module]
    target_path = target_dir / staged_file

    try:
        backup_path = None
        if backup and target_path.exists():
            backup_dir = BUILDS_DIR / "backups"
            os.makedirs(backup_dir, exist_ok=True)
            ts = time.strftime("%Y%m%d_%H%M%S")
            backup_name = f"{staged_file}.bak.{ts}"
            backup_path = backup_dir / backup_name
            shutil.copy2(str(target_path), str(backup_path))
            log(f"📦 Backup created: {backup_path}")

        # Copy staged file to target
        shutil.copy2(str(staged_path), str(target_path))

        # Update metadata
        meta_path = STAGING_DIR / f"{staged_file}.meta.json"
        if meta_path.exists():
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            meta["status"] = "promoted"
            meta["promoted_to"] = f"{target_module}/{staged_file}"
            meta["promoted_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            meta["backup"] = str(backup_path) if backup_path else None
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)

        _log_action("promote", staged_file, f"Promoted to {target_module}/{staged_file}")

        return {
            "status": "promoted",
            "from": f"staging/{staged_file}",
            "to": f"{target_module}/{staged_file}",
            "backup": str(backup_path) if backup_path else None,
            "message": f"✅ Successfully promoted {staged_file} to {target_module}/",
        }
    except Exception as e:
        return {"error": f"Promotion failed: {e}"}


def workspace_rollback(target_module, filename):
    """Rollback a promoted file to its most recent backup.

    Args:
        target_module: The module where the file was promoted to
        filename: The filename to rollback

    Returns:
        dict with rollback status
    """
    if target_module not in PROMOTABLE_TARGETS:
        return {"error": f"Invalid target: '{target_module}'"}

    target_path = PROMOTABLE_TARGETS[target_module] / filename
    backup_dir = BUILDS_DIR / "backups"

    if not backup_dir.exists():
        return {"error": "No backups directory found"}

    # Find latest backup
    backups = sorted(backup_dir.glob(f"{filename}.bak.*"), reverse=True)
    if not backups:
        return {"error": f"No backups found for {filename}"}

    latest = backups[0]

    try:
        shutil.copy2(str(latest), str(target_path))
        _log_action("rollback", filename, f"Rolled back {target_module}/{filename} from {latest.name}")
        return {
            "status": "rolled_back",
            "restored_from": latest.name,
            "target": f"{target_module}/{filename}",
        }
    except Exception as e:
        return {"error": f"Rollback failed: {e}"}


# ==========================================
# BUILD REPORTS
# ==========================================

def workspace_build_report():
    """Generate a full workspace status report.

    Returns:
        dict with feature count, test results, staged files, and promotion history
    """
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "features": _count_files(FEATURES_DIR),
        "tests": _count_files(TESTS_DIR),
        "staged": _count_files(STAGING_DIR, include_meta=False),
        "builds": _count_files(BUILDS_DIR),
        "recent_actions": _get_recent_actions(10),
    }

    # Staged file details
    staged_files = []
    for f in STAGING_DIR.glob("*.py"):
        meta_path = STAGING_DIR / f"{f.name}.meta.json"
        meta = {}
        if meta_path.exists():
            try:
                with open(meta_path, "r", encoding="utf-8") as fp:
                    meta = json.load(fp)
            except Exception:
                pass
        staged_files.append({
            "file": f.name,
            "status": meta.get("status", "unknown"),
            "description": meta.get("description", ""),
            "staged_at": meta.get("staged_at", ""),
        })
    report["staged_details"] = staged_files

    # Save report
    report_path = BUILDS_DIR / f"workspace_report_{time.strftime('%Y%m%d_%H%M%S')}.json"
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    except Exception:
        pass

    return report


# ==========================================
# READ MAIN CODEBASE (Read-Only)
# ==========================================

def workspace_read_main(module, filename):
    """Read a file from the main codebase (read-only, no edits).

    Allows agents to inspect existing code before developing replacements.

    Args:
        module: Module name (e.g. 'core', 'services', 'tools')
        filename: The filename to read

    Returns:
        dict with file content
    """
    if module not in PROMOTABLE_TARGETS:
        return {"error": f"Invalid module: '{module}'. Valid: {list(PROMOTABLE_TARGETS.keys())}"}

    target = PROMOTABLE_TARGETS[module] / filename
    if not target.exists():
        return {"error": f"File not found: {module}/{filename}"}

    try:
        with open(target, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content, "path": f"{module}/{filename}", "size": len(content)}
    except Exception as e:
        return {"error": f"Read failed: {e}"}


def workspace_list_main(module):
    """List files in a main codebase module directory.

    Args:
        module: Module name (e.g. 'core', 'services', 'tools')

    Returns:
        dict with file listing
    """
    if module not in PROMOTABLE_TARGETS:
        return {"error": f"Invalid module: '{module}'. Valid: {list(PROMOTABLE_TARGETS.keys())}"}

    target = PROMOTABLE_TARGETS[module]
    if not target.exists():
        return {"error": f"Module directory not found: {module}"}

    try:
        items = []
        for item in sorted(target.iterdir()):
            if item.name.startswith("__pycache__"):
                continue
            items.append({
                "name": item.name,
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None,
            })
        return {"module": module, "items": items, "count": len(items)}
    except Exception as e:
        return {"error": f"List failed: {e}"}


# ==========================================
# RAG INDEXING
# ==========================================

def workspace_rag_index(text, source="agent_verified", doc_type="general", relevance_confirmed=False):
    """Add validated content to the long-term memory (RAG).
    
    Args:
        text: The content to index (min 1500 chars)
        source: Source identifier
        doc_type: Category (default: general)
        relevance_confirmed: Must be True to bypass Phase 5 RAG gate
    """
    from agents.rag_engine import add_document
    count = add_document(text, source=source, doc_type=doc_type, relevance_confirmed=relevance_confirmed)
    if count > 0:
        return {"status": "indexed", "chunks": count, "message": f"Successfully indexed {count} chunks."}
    return {"status": "failed", "message": "Indexing rejected. Check content length (>1500) and relevance_confirmed=True."}


# ==========================================
# INTERNAL HELPERS
# ==========================================

def _resolve_workspace_path(path):
    """Resolve a relative path to an absolute workspace path.
    Prevents directory traversal attacks.
    """
    try:
        full = (WORKSPACE_DIR / path).resolve()
        # Security: ensure the path is inside the workspace
        if not str(full).startswith(str(WORKSPACE_DIR.resolve())):
            return {"error": "Path escapes workspace boundary. Access denied."}
        return full
    except Exception as e:
        return {"error": f"Invalid path: {e}"}


def _log_action(action, target, details=""):
    """Log a workspace action to the workspace log file."""
    entry = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "action": action,
        "target": target,
        "details": details,
    }
    try:
        log_file = LOGS_DIR / "workspace_actions.jsonl"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass
    log(f"🏗️ [{action.upper()}] {target} — {details}")


def _count_files(directory, include_meta=True):
    """Count files in a directory."""
    if not directory.exists():
        return 0
    count = 0
    for f in directory.iterdir():
        if f.is_file():
            if not include_meta and f.name.endswith(".meta.json"):
                continue
            count += 1
    return count


def _get_recent_actions(n=10):
    """Get the last N workspace actions from the log."""
    log_file = LOGS_DIR / "workspace_actions.jsonl"
    if not log_file.exists():
        return []
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        actions = []
        for line in lines[-n:]:
            try:
                actions.append(json.loads(line.strip()))
            except Exception:
                pass
        return actions
    except Exception:
        return []


# ==========================================
# TOOL REGISTRY (for agent_loop integration)
# ==========================================

WORKSPACE_TOOLS = {
    "ws_create": workspace_create_file,
    "ws_read": workspace_read_file,
    "ws_edit": workspace_edit_file,
    "ws_delete": workspace_delete_file,
    "ws_list": workspace_list,
    "ws_search": workspace_search,
    "ws_run": workspace_run_python,
    "ws_run_inline": workspace_run_inline,
    "ws_run_tests": workspace_run_tests,
    "ws_stage": workspace_stage,
    "ws_review": workspace_review,
    "ws_promote": workspace_promote,
    "ws_rollback": workspace_rollback,
    "ws_report": workspace_build_report,
    "ws_read_main": workspace_read_main,
    "ws_list_main": workspace_list_main,
    "ws_web_search": web_search,
    "ws_web_get": web_get_content,
    "ws_web_deep": web_deep_research,
    "ws_web_history": get_search_history,
    "ws_web_clear_history": clear_search_history,
    "ws_rag_index": workspace_rag_index,
}

# Tool schemas for validation
WORKSPACE_TOOL_SCHEMAS = {
    "ws_create": {"required": ["path", "content"], "optional": ["overwrite"]},
    "ws_read": {"required": ["path"]},
    "ws_edit": {"required": ["path", "old_content", "new_content"]},
    "ws_delete": {"required": ["path"]},
    "ws_list": {"required": [], "optional": ["subdir"]},
    "ws_search": {"required": ["query"], "optional": ["subdir"]},
    "ws_run": {"required": ["path"], "optional": ["args", "timeout"]},
    "ws_run_inline": {"required": ["code"], "optional": ["timeout"]},
    "ws_run_tests": {"required": [], "optional": ["test_path", "pattern", "timeout"]},
    "ws_stage": {"required": ["source_path"], "optional": ["description"]},
    "ws_review": {"required": ["staged_file"]},
    "ws_promote": {"required": ["staged_file", "target_module"], "optional": ["backup"]},
    "ws_rollback": {"required": ["target_module", "filename"]},
    "ws_report": {"required": []},
    "ws_read_main": {"required": ["module", "filename"]},
    "ws_list_main": {"required": ["module"]},
    "ws_web_search": {"required": ["query"], "optional": ["max_results", "enrich", "summarize", "context"]},
    "ws_web_get": {"required": ["url"], "optional": ["summarize_content"]},
    "ws_web_deep": {"required": ["query"], "optional": ["max_searches", "context"]},
    "ws_web_history": {"required": [], "optional": ["limit", "query_filter"]},
    "ws_web_clear_history": {"required": []},
    "ws_rag_index": {"required": ["text"], "optional": ["source", "doc_type", "relevance_confirmed"]},
}
