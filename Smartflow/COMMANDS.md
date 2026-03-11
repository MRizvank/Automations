# ⌨️ Relay Command Reference

This guide contains all the commands needed to operate, automate, and test the Relay AI system.

---

## 🚀 1. Running the System

### Start the Telegram Bot (Main Interface)
```powershell
python main.py --mode bot
# OR
./run_bot.bat
```

### Start the Telegram Bot WITHOUT Dashboard
```powershell
python main.py --mode bot --no-dashboard
```

### Start the Admin Dashboard (Web UI)
```powershell
python dashboard/server.py
# Access at http://localhost:8000
```

### Run Talktime Automation (CLI Mode)
```powershell
python main.py --mode talktime
```

### Run Campaign Automation (CLI Mode)
```powershell
python main.py --mode campaign
```

### Run the Scheduler
```powershell
python main.py --mode scheduler
```

### Run the Agent (CLI Mode)
```powershell
python main.py --mode agent --goal "Test GET /campaign endpoint"
```

### Kill Relay Process
```powershell
python main.py --mode kill
```

---

## 🤖 2. Telegram Bot Commands

### Core Commands
| Command | Description |
|---------|-------------|
| `/start` | Show main menu |
| `/help` | Full command list |
| `/status` | View recent system logs |
| `/talktime` | Trigger talktime report |
| `/campaign` | Trigger campaign automation |

### Intelligence Commands (v3.0)
| Command | Description |
|---------|-------------|
| `/health` | Real-time system diagnostics (CPU, RAM, Ollama, health score) |
| `/report` | AI self-assessment — learned patterns, error frequency, model performance |
| `/react <goal>` | Start a ReAct reasoning chain (Thought → Action → Observation loop) |
| `/rag <query>` | Semantic search across the RAG knowledge base |
| `/rag_index` | Index the entire codebase into the RAG vector store |
| `/web <query>` | Direct web search (v3.2.6 Three-Tier Engine + Background RAG injection) |
| `/learn` | Scan market trends and generate insights (Autonomous Learning trigger) |
| `/mas <goal>` | Start a Multi-Agent collaborative session (Mission Control) |
| `/mas_stop` | Force-stop the active Multi-Agent mission (Alias: `/mas_kill`) |
| `/agent_mode <role>` | **(v4.0)** Stick a specific persona to your chat (`orchestrator`, `researcher`, `developer`, `critic`, `off`) |
| `/model <name>` | **(v4.0)** Manually select an Ollama model for the chat session |
| `/chat_reset` | **(v4.0)** Clear all custom model and persona preferences |
| `/sys_clean` | Cleanup background Chrome processes (Alias: `/kill_bg`) |

### 🛡️ Reliability Governor Commands (v3.1)
| Command | Description |
|---------|-------------|
| `/reliability` | Full reliability governor dashboard (health, error rate, breakers, alerts) |
| `/metrics` | Full observability metrics (error rates, latency, model performance) |
| `/cb_status` | Circuit breaker states for all services |
| `/cb_reset <name>` | Force-reset a circuit breaker (`ollama`, `telegram`, `web_api`) |
| `/alerts` | Show recent system alerts (last 10) |
| `/clear_alerts` | Clear the alert log |
| `/healing` | Self-healing history (recovery attempts) |
| `/errors` | Known error patterns from adaptive learning |
| `/errors_frequent` | Frequently recurring errors (frequency >= 3) |
| `/structured_log` | Recent structured JSON log entries (last 8) (Alias: `/slog`) |
| `/full_diagnostic` | Deep system diagnostic (resources, trends, adaptive config) |
| `/health_trend` | Health score trend over time (last 20 snapshots) |

### Menu Buttons
The Telegram keyboard provides quick access:
```
📞 Run Talktime    | 📢 Run Campaign
 ReAct Agent     | 📚 RAG Index
🤖 Multi-Agent Task | � System Status
🩺 System Health   | � Self Report
�️ Reliability     | 🧠 Persona (v4.0)
🤖 Model (v4.0)    | � Alerts Log
🧹 Clean (v4.0)    | ℹ️ Help
```

---

## 🧠 3. ReAct Agent

The ReAct agent uses a Thought → Action → Observation loop with these tools:

| Tool | Description |
|------|-------------|
| `search(query)` | Search the RAG knowledge base |
| `web_search(query)` | Search the internet via DuckDuckGo |
| `web_get(url)` | Extract content from a specific web page |
| `read_file(path)` | Read a file from the filesystem |
| `list_files(directory)` | List files in a directory |
| `calculate(expression)` | Evaluate a math expression |
| `system_status()` | Check current system health |
| `conclude(answer)` | Provide the final answer |

### Examples
```
/react How does the campaign API authentication work?
/react What files are related to talktime automation?
/react Calculate the average response time from logs
```

---

## 📚 4. RAG Knowledge Base

### Index Your Codebase
```powershell
# Via Telegram
/rag_index

# Via CLI
$env:PYTHONPATH="."
python -c "from agents.rag_engine import add_directory; add_directory('.')"
```

### Search the Knowledge Base
```
/rag campaign API endpoint
/rag talktime automation
/rag selenium webdriver
```

### Index Scraped API Docs (Legacy Vector Store)
```powershell
$env:PYTHONPATH="."
python scripts/index_docs.py
```

---

## 🩺 5. System Monitoring

### Via Telegram
```
/health          — Real-time diagnostics with health score
📈 Self Report   — AI self-assessment with recommendations
/full_diagnostic — Deep system diagnostic with trends
/health_trend    — Health score chart over time
```

### Performance Tiers
| Tier | Score | Effect |
|------|-------|--------|
| 🟢 Optimal | 80-100 | Full speed, all features |
| 🟡 Moderate | 60-79 | Reduced concurrency |
| 🟠 Degraded | 40-59 | Lighter models, no web search |
| 🔴 Critical | 0-39 | Emergency mode, essential only |

### Check Hardware Status (Ollama)
```powershell
ollama list
ollama ps
```

---

## 🤖 6. Multi-Agent System (MAS)

### Run a collaborative session (CLI)
```powershell
$env:PYTHONPATH="."
python agents/multi/run_mas.py "Your goal string"
```

### Via Telegram
```
/mas Research how to optimize lead list API
/mas Build a new notification module and test it
```

---

## 🏗️ 7. Agent Development Workspace

### Overview
The `./teams/` directory is a **full-powered development sandbox** where agents can:
- ✍️ **Code** — Create new modules and scripts
- ✏️ **Edit** — Modify existing workspace files
- 📖 **Read** — Inspect workspace AND main codebase files
- 🧪 **Test** — Write and run test suites
- 🏗️ **Build** — Develop complete features end-to-end
- ✅ **Evaluate** — Run tests, review output, validate behavior
- 🚀 **Promote** — Move approved code into the main codebase (`core/`, `services/`, `tools/`, etc.)
- ⏪ **Rollback** — Revert a promotion if something breaks

### Directory Structure
```
teams/
├── features/     ← New feature modules being developed
├── tests/        ← Test scripts written by agents
├── staging/      ← Code ready for review & promotion
├── logs/         ← Build & test action logs
└── builds/       ← Build artifacts, test reports, backups
```

### Development Workflow
```
1. Develop in teams/features/
2. Write tests in teams/tests/
3. Run tests → all must pass
4. Stage passing code to teams/staging/
5. Critic reviews staged code
6. Promote approved code to main codebase
7. Verify with system tests
```

### Workspace Tools (18 Tools available to ALL Agents)
| Tool | Description |
|------|-------------|
| `ws_create(path, content)` | Create a new file in workspace |
| `ws_read(path)` | Read a workspace file |
| `ws_edit(path, old, new)` | Search-and-replace edit a file |
| `ws_delete(path)` | Delete a workspace file |
| `ws_list(subdir)` | List workspace contents |
| `ws_search(query)` | Search across workspace files |
| `ws_run(path)` | Execute a Python script |
| `ws_run_inline(code)` | Execute inline Python code |
| `ws_run_tests()` | Run all tests in `teams/tests/` |
| `ws_stage(path, desc)` | Stage code for review |
| `ws_review(file)` | Review a staged file with diff |
| `ws_promote(file, target)` | Promote staged code to main |
| `ws_rollback(module, file)` | Rollback a promotion |
| `ws_report()` | Full workspace status report |
| `ws_read_main(module, file)` | Read main codebase file (read-only) |
| `ws_list_main(module)` | List main codebase module files |
| `ws_web_search(query)` | Workspace-integrated web search |
| `ws_web_get(url)` | Workspace-integrated content extraction |

### Promotable Targets
Code can be promoted from staging into these main modules:
| Target | Directory |
|--------|-----------|
| `core` | `core/` |
| `services` | `services/` |
| `tools` | `tools/` |
| `agents` | `agents/` |
| `jobs` | `jobs/` |
| `workflows` | `workflows/` |
| `scripts` | `scripts/` |

### Telegram Commands
| Command | Description |
|---------|-------------|
| `/workspace` | Full workspace status report |
| `/ws_list` | Browse workspace files |
| `/ws_list features` | Browse a specific subdirectory |
| `/ws_tests` | Run all workspace tests |
| `🏗️ Workspace` | Keyboard button for workspace report |

### Example: Agent Building a Feature
```
User: /mas Build a utility to format phone numbers and add it to tools/
                              ↓
Orchestrator: Delegates to Developer & Researcher
                              ↓
Developer: ws_read_main("tools", "file_browser.py")  ← study existing patterns
Developer: ws_create("features/phone_formatter.py", "...")  ← write the module
Developer: ws_create("tests/test_phone_formatter.py", "...")  ← write tests
Developer: ws_run_tests()  ← run tests
                              ↓
           Tests pass? → ws_stage("features/phone_formatter.py", "Phone number formatter")
                              ↓
Critic: ws_review("phone_formatter.py")  ← code review with diff
Critic: [VERDICT]: Approved
                              ↓
Developer: ws_promote("phone_formatter.py", "tools")  ← promote to tools/
                              ↓
           ✅ Feature is now live in main codebase (with backup)
```

---

## 🛡️ 8. Reliability Governor

### Core Components
| Component | File | Description |
|-----------|------|-------------|
| Reliability Engine | `core/reliability.py` | Safe execute, structured logging, iteration guards, alerting, self-healing |
| Circuit Breakers | `core/circuit_breaker.py` | Ollama, Telegram, Web API circuit breakers (CLOSED→OPEN→HALF_OPEN) |
| Observability | `core/observability.py` | Rolling metrics, error rates, latency tracking, health trends |
| Error Handler | `core/error_handler.py` | Global exception handler with root cause analysis |

### Circuit Breaker Config
| Breaker | Failure Threshold | Recovery Timeout |
|---------|-------------------|------------------|
| Ollama | 5 failures | 60s |
| Telegram | 3 failures | 120s |
| Web API | 5 failures | 90s |

### Key Features
- **`safe_execute()`** — Universal try/catch wrapper with retry, fallback, and structured logging
- **`IterationGuard`** — Prevents infinite loops in ReAct agents (max 5 iterations)
- **`LLMGuard`** — Monitors LLM latency and triggers adaptive actions
- **`ConcurrencyGuard`** — Semaphore-based concurrency limiter
- **`agent_spawn_guard()`** — Prevents recursive agent spawning (max 3 nested)
- **`install_global_exception_handler()`** — Catches ALL unhandled exceptions system-wide

---

## 🧪 9. Testing & Verification

### Run Full System Test
```powershell
$env:PYTHONPATH="."
python test_full_system.py
```

### Test General Decisions
```powershell
$env:PYTHONPATH="."
python scripts/test_decision.py
```

### Test Telegram-MAS Integration
```powershell
$env:PYTHONPATH="."
python scripts/test_telegram_mas.py
```

---

## 📦 10. Maintenance

### Clean LLM Cache
```powershell
Remove-Item -Path "data/llm_cache.json"
```

### Clean RAG Index
```powershell
Remove-Item -Path "data/rag/vector_index.json"
```

### Clean Learning Data
```powershell
Remove-Item -Path "data/learning/*" -Recurse
Remove-Item -Path "data/monitor/*" -Recurse
```

### Clean Reliability Logs
```powershell
Remove-Item -Path "data/reliability/*" -Recurse
```

### Rotate/Clear Logs
```powershell
python scripts/rotate_logs.py
```

---

## ⚙️ 11. Environment Setup

Ensure your `.env` is in `config/.env` with these keys:

### Required
- `TELEGRAM_BOT_TOKENS` — Comma-separated Telegram bot tokens
- `TELEGRAM_ALLOWED_USERS` — Allowed user IDs
- `OLLAMA_URL` — Ollama API URL (default: `http://localhost:11434/api/chat`)
- `CLOUDPHONE_USERNAME` — SmartFlo API username
- `CLOUDPHONE_PASSWORD` — SmartFlo API password

### Optional
- `TELEGRAM_BOT_TOKEN` — Single bot token (legacy, use `TELEGRAM_BOT_TOKENS`)
- `TELEGRAM_CHAT_ID` — Default chat ID
- `LLM_PROVIDER` — LLM provider (default: `ollama`)
- `MODEL_VERSION` — Model version (default: `qwen2.5:7b`)
- `ANTHROPIC_API_KEY` — Anthropic API key (cloud LLM)
- `OPENAI_API_KEY` — OpenAI API key (cloud LLM)
- `BRAVE_SEARCH_API_KEY` — Brave search API key

### Reliability Governor Settings
- `RELIABILITY_MAX_RETRIES` — Max retries for safe_execute (default: `2`)
- `RELIABILITY_TASK_TIMEOUT_S` — Task timeout in seconds (default: `300`)
- `REACT_MAX_ITERATIONS` — Max ReAct loop iterations (default: `5`)
- `LLM_LATENCY_THRESHOLD_S` — LLM latency warning threshold (default: `60`)
- `CONSECUTIVE_LLM_FAIL_LIMIT` — Consecutive failures before action (default: `3`)
- `HEALTH_SCORE_ALERT_THRESHOLD` — Health alert trigger (default: `60`)
- `TOOL_FAILURE_RATE_THRESHOLD` — Tool error rate alert (default: `0.30`)
- `MEMORY_USAGE_ALERT_PERCENT` — Memory alert threshold (default: `85`)
- `ALERT_COOLDOWN_S` — Duplicate alert cooldown (default: `300`)
- `CB_OLLAMA_FAILURE_THRESHOLD` / `CB_OLLAMA_RECOVERY_TIMEOUT` — Ollama breaker config
- `CB_TELEGRAM_FAILURE_THRESHOLD` / `CB_TELEGRAM_RECOVERY_TIMEOUT` — Telegram breaker config
- `MAX_CONCURRENT_LLM` — Max parallel LLM calls (default: `2`)
- `MAX_NESTED_AGENTS` — Max nested agent spawns (default: `3`)

### Required Ollama Models
```powershell
ollama pull qwen2.5:7b-instruct-q4_K_M    # Primary logic
ollama pull llama3.2:1b                     # Fast fallback
ollama pull nomic-embed-text                # RAG embeddings
```

---

## 🖥️ 12. Web Dashboard (API Reference)

### Interactive Commands via Web UI
The dashboard at `http://localhost:8000` supports:
- **Type any command** in the terminal input (same as Telegram: `/status`, `/react <goal>`, etc.)
- **Free-form chat** — any non-command text goes to the AI

### Dashboard REST APIs
```
GET  /api/status          → System metrics, agent states, logs, analysis
GET  /api/models          → List all available Ollama models + active model
POST /api/models          → Switch active model: {"model": "llama3.2:3b"}
POST /api/command         → Send command: {"command": "/status"}
POST /api/control         → Admin action: {"action": "stop|resume|terminate"}
GET  /api/session_details → Fetch full session log: ?id=<session_id>
```

---

## 📊 13. Logs & Monitoring

### View Daily JSON Log
```powershell
Get-Content logs/daily.json | ConvertFrom-Json
```

### View Live Logs
```powershell
Get-Content logs/recent.log -Tail 20 -Wait
```

### View Health History
```powershell
Get-Content data/monitor/health_history.json | ConvertFrom-Json | Select-Object -Last 10
```

### View Learning Metrics
```powershell
Get-Content data/learning/response_metrics.json
```

### View Structured Logs
```powershell
Get-Content data/reliability/structured_log.jsonl -Tail 20
```

### View Alert History
```powershell
Get-Content data/reliability/alerts.jsonl -Tail 10
```

### View Self-Healing History
```powershell
Get-Content data/reliability/self_heal_log.jsonl -Tail 10
```

### View Observability Trends
```powershell
Get-Content data/reliability/observability_trends.jsonl -Tail 20
```
