# 🏗️ Agent Development Workspace — User Guide (v3.2.7)
**Autonomous Engineering. Verified Deployments. Atomic Consistency.**

The **Agent Development Workspace** is a state-of-the-art sandboxed environment where AI agents can autonomously develop, test, and promote complete software features. It bridges the gap between AI-generated code and production-ready deployments by enforcing a rigorous **Develop → Test → Stage → Review → Promote** pipeline.

---

## 📖 Core Concept

Relay's agents no longer just "suggest" code; they now possess their own dedicated engineering laboratory located in the `./teams/` directory. Within this boundary, agents have full CRUD (Create, Read, Update, Delete) permissions to experiment, write scripts, and run test suites without risking the stability of the main system.

Only after a feature is **fully tested** and **peer-reviewed** by the Critic agent using the v3.2 Security Audit protocol can it be promoted to the core codebase.

---

## 📂 Directory Structure

The workspace is organized into a standard software engineering hierarchy:

```text
teams/
├── features/     ← New feature modules and logic scripts
├── tests/        ← Comprehensive test suites (test_*.py)
├── staging/      ← Code ready for review & promotion
├── logs/         ← History of all workspace actions (JSONL)
└── builds/       ← Build artifacts, test reports, and backups
    └── backups/  ← Snapshots of main code before promotion
```

---

## 🛠️ The 18 Workspace Tools

The system provides **18 specialized tools** accessible via the `ws_*` prefix. All agents have universal access to these tools.

### ✍️ Authoring & CRUD
| Tool | Arguments | Description |
| :--- | :--- | :--- |
| `ws_create` | `(path, content)` | Create a new file in features or tests (Atomic). |
| `ws_edit` | `(path, old, new)`| Perform atomic search-and-replace edits. |
| `ws_delete` | `(path)` | Delete a file or directory. |
| `ws_read` | `(path)` | Read the contents of a workspace file. |

### 🔍 Discovery & Research
| Tool | Arguments | Description |
| :--- | :--- | :--- |
| `ws_list` | `(subdir)`| List files in a workspace directory. |
| `ws_search` | `(query)` | Full-text search across all workspace files. |
| `ws_read_main` | `(module, file)`| Read a file from the main codebase (Read-Only). |
| `ws_list_main` | `(module)` | List files in a main codebase module. |
| `ws_web_search` | `(query)` | Search the internet for real-time context. |
| `ws_web_get` | `(url)` | Extract content from a specific URL. |

### 🧪 Execution & Testing
| Tool | Arguments | Description |
| :--- | :--- | :--- |
| `ws_run` | `(path)` | Execute a Python script inside the workspace. |
| `ws_run_inline` | `(code)` | Execute a snippet of inline Python code. |
| `ws_run_tests` | `()` | Run all `test_*.py` files in the `teams/tests/` dir. |

### 🚀 Promotion Pipeline
| Tool | Arguments | Description |
| :--- | :--- | :--- |
| `ws_stage` | `(path, desc)` | Move passing code to staging area with metadata. |
| `ws_review` | `(file)` | Inspect a staged file (Critic-only tool). |
| `ws_promote` | `(file, target)`| Push staged code to main (core/services/tools/etc). |
| `ws_rollback` | `(module, file)`| Instantly revert a promotion using a backup. |
| `ws_report` | `()` | Generate a full status report of the workspace. |

---

## 🔄 The Development Workflow

Every successful agent-led project follows these strictly enforced steps:

### 1. 📝 Develop
The **Developer** agent creates the logic in `teams/features/`.
*Example tool use:* `ws_create("features/notifier.py", "...")`

### 2. 🧪 Test
The **Developer** writes unit tests in `teams/tests/` and executes them.
*Example tool use:* `ws_run_tests()`
*Constraint:* All tests **must pass** before the next step.

### 3. 📦 Stage
Passing code is moved to `teams/staging/`. A metadata file (`.meta.json`) is created containing the description and timestamp.
*Example tool use:* `ws_stage("features/notifier.py", "SMS Notification Module")`

### 4. 🧐 Review
The **Critic** agent reviews the staged code using `ws_review()`. It compares the new code against any existing files and provides a verdict.

### 5. 🚀 Promote
Upon approval, the **Developer** promotes the code to the main codebase.
*Example tool use:* `ws_promote("notifier.py", "services")`
*Result:* File is moved to `services/notifier.py`. A backup of any existing file is saved to `teams/builds/backups/`.

---

## 🤖 Multi-Agent Integration

The workspace is deeply integrated into the **Multi-Agent System (MAS)**.

- **Developer Agent**: v3.2 Software Architect profile. Heavily biased towards atomic operations and self-testing.
- **Orchestrator**: v3.2 Strategist. Directs missions and manages web-gap analysis.
- **Critic**: v3.2 Security Auditor. Specialized in diff analysis, blast-radius assessment, and logic-lock enforcement.

To start a development session, use:
`/mas Build a advanced notification service and add it to services/`

---

## 📡 User Interface (Telegram)

You can monitor and manage the workspace directly via the Telegram bot:

- **🏗️ Workspace (Button)**: Shows a snapshot of current features, tests, and staged items.
- **`/workspace`**: Full status report including recent actions.
- **`/ws_list <subdir>`**: Browse the workspace file tree.
- **`/ws_tests`**: Execute all workspace tests and get a pass/fail report in real-time.

---

## 🛡️ Safety & Reliability

1. **Path Isolation**: Agents are physically restricted to the `./teams/` boundary for write operations.
2. **Backups**: Every time an agent uses `ws_promote`, the system takes a timestamped snapshot of the target location.
3. **Rollbacks**: If a promoted feature introduces a regression, use `ws_rollback` to instantly swap the production file with the last known good backup.
4. **Action Logging**: Every action — from a file creation to a test execution — is recorded in `teams/logs/workspace_actions.jsonl` for auditability.

---

## 🎓 Tutorial: Building your first feature

**Goal**: Create a string formatter and add it to `tools/`.

1. **Start the session**:
   `/mas Build a utility for slugifying strings and save to tools/`
2. **Agent creates logic**:
   Developer uses `ws_create("features/slugger.py", "...")`
3. **Agent writes tests**:
   Developer uses `ws_create("tests/test_slugger.py", "...")`
4. **Agent runs checks**:
   `ws_run_tests()` → *Wait for ✅ PASS*
5. **Agent stages code**:
   `ws_stage("features/slugger.py", "String slugification tool")`
6. **Agent promotes**:
   `ws_promote("slugger.py", "tools")`
7. **Verification**:
   Check `tools/slugger.py` — it's live!

---

*Relay v4.0 — The future of autonomous engineering.*
