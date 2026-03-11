# 📝 Relay Change Log

All major changes, features, and optimizations are documented here with the specific reasoning behind them.

---

### [2026-02-28] - v4.0.2: Hardened Security & Boundary Governance
#### Added
- **Path Safety Gate**: Implemented a mandatory boundary validator for all agent file operations (`read_file`, `list_files`). Strictly blocks traversal outside the codebase and denies access to `config/`, `.env`, and `logs/`.
- **SSRF Protection**: Hardened `web_get_content` with a protocol-gate (only http/https) and an internal host blacklist (localhost, 127.0.0.1, private IPs) to prevent internal network probing.
- **Static Execution Analysis**: Added a security scanner to `ws_run` and `ws_run_inline` that blocks destructive commands (`os.system`, `shutil.rmtree`, etc.).

#### Optimized
- **Hardened Math Tool**: Replaced insecure `eval()` in ReAct with a sandboxed environment (`__builtins__: {}`) and strict character filtering.

---

### [2026-02-28] - v4.0.1: Autonomous Learning & Reasoning
#### Added
- **Knowledge Gap Protocol**: Agents now explicitly recognize missing data (API specs, situational facts) and perform autonomous web research instead of hallucinating.
- **Autonomous Learning**: High-signal web findings (>1500 chars) are now persistently indexed into the RAG vector store during missions, allowing the system to grow its knowledge base over time.
- **High-Signal Reasoning**: Refined the reasoning gate to prioritize detailed architectural logic and verification strategy over simple verbosity limits.

#### Optimized
- **Commander Upgrade**: Increased Orchestrator model from 1B to 3B to improve FSM logic and complex delegation decisions.
- **Protocol v1.1 Implementation**: Hardened the Universal Web Protocol across all specialized modes (Error Analysis, Architecture, etc.).

---

### [2026-02-28] - v4.0: The Relay Transformation
#### Changed
- **Global Rebranding**: Entire Smartflow codebase renamed to **Relay**. Updated all documentation, code comments, log messages, and bot responses.
- **FSM Orchestration**: Replaced open ReAct loops with a strict **Finite State Machine** (INIT → DEVELOP → TEST → STAGE → REVIEW → PROMOTE → REPORT).
- **LLM Latency Optimization**: Role-based model routing (Orchestrator=Fast, Developer=Coder, etc.) and token usage logging. Reduced system prompt payloads by 60%.
- **Persona Hardening**: Rewrote all specialist profiles to be deterministic and tool-first. No more creative speculation or simulated success.

#### Added
- **Sanitized Tool Workspace**: Strict sandbox enforcement. All writes blocked outside `./teams/`. Added tool verification layer with path safety checks.
- **Memory Discipline**: Vector store now has a **500-entry cap** with LRU decay and a **0.3 relevance filter** to prevent context contamination.

---

### [2026-02-28] - v3.2: Web Intelligence & Atomic Workspace
- **Centralized Web Tools**: Merged internal ReAct web search into a unified utility used by both ReAct, MAS, and the Telegram `/web` command.
- **Enhanced Agent Personas**: Upgraded all agent profiles (Orchestrator, Researcher, Developer, Critic) with specialized v3.2 directives for web retrieval and security auditing.
- **Telegram `/web` Command**: Direct internet search interface for users.
- **Task-Based Model Routing**: Improved keyword detection in `llm_service.py` to better distinguish between Research and Coding tasks for optimal routing.

### [2026-02-28] - v3.2.6: Optimized Intelligence
#### Added
- **Background RAG Indexing**: Integrated findings from `web_search` and `web_get_content` into the memory context via background threads. This eliminates Tool Latency, providing instant feedback to user/agent.
- **Three-Tier Fallback Search**: Enhanced `web_tools.py` with a prioritized protocol: Native DDGS → Selenium Browser Emulation → Static HTML Scraping. Ensures "100% Reliable" results in all network conditions.
- **Prioritized Content Extraction**: Upgraded `web_get_content` with a BS4-powered prioritizer (p, li, h1-3) to focus on core text and discard clutter (navbars, footers, etc.).
- **Increased Context window**: Expanded content extraction cap to 10,000 characters for complex research.

### [2026-02-28] - v3.2.7: Reliable Memory
#### Fixed
- **MAS Session Analysis**: Resolved a critical "VectorStore object is not callable" bug in `core/multi_agent.py` by switching to the correct `.add()` method for storing long-term insights. Ensures mission learning survives across sessions.
#### Added
- **Global Tool Empowerment**: Updated Multi-Agent logic to officially allow **all agents** (Researcher, Orchestrator, Critic) to execute workspace and web tools directly. This removes execution bottlenecks previously centered only on the Developer agent.
- **Web Dashboard Evolution**: Upgraded the Operator Panel to v3.2.7 with real-time RAG Background Indexing visualization, a new "Operator Guide" documentation bridge, and integrated resource management buttons.
- **Management Commands**: Implemented `/mas_stop` and `/sys_clean` to allow manual termination of agent sessions and atomic cleanup of orphaned browser processes (Chrome/Chromedriver).

### [2026-02-28] - v3.2.5: Hardened Web Intelligence
#### Added
- **Dual-Engine Protocol**: Implemented a high-reliability fallback system in `web_tools.py`. Primary engine uses the native `ddgs` library; if blocked, it automatically drops a "Selenium Hammer" (Chrome) to scrape results via browser emulation.
- **Multi-Selector Logic**: Selenium fallback now uses a tiered selector approach (H3, BNeawe, VwiC3b, search-div) to ensure results are captured even if Google/DDG HTML structure changes.
- **BeautifulSoup Content Extraction**: Replaced raw regex extraction with `bs4` tag-aware cleaning (removing script/nav/footer) for cleaner technical context and higher RAG accuracy.
- **Increased Context Window**: Expanded `web_get_content` limit to 8k characters to provide agents with deeper technical documentation.

#### Optimized
- **Researcher Intelligence**: Expanded Researcher agent to act as a "Web Liaison," cross-referencing local documentation with real-time internet data.
- **Developer Persona**: Refocused to "Software Architect," enforcing strict self-testing and workspace tool discipline.

#### Fixed
- **Workspace Tool Selection**: Fixed logic error in `react_agent.py` where old web search code was shadowed by the new centralized tool.
- **Persona Clarity**: Resolved ambiguous instructions in Orchestrator role that led to "doing" tasks instead of delegating.

---

### [2026-02-27] - v3.0: Intelligence Engine Overhaul
#### Added
- **System Monitor Agent (`agents/system_monitor.py`)**: Real-time health monitoring (CPU, memory, disk, Ollama status). Calculates a 0-100 health score and maps to performance tiers (optimal/moderate/degraded/critical). Background thread runs every 120s with Telegram alerts on tier changes.
- **RAG Engine (`agents/rag_engine.py`)**: Retrieval-Augmented Generation using Ollama `nomic-embed-text` embeddings. File-based vector store with cosine similarity search. Supports document, file, and directory ingestion with paragraph-aware chunking.
- **ReAct Agent (`agents/react_agent.py`)**: Reasoning + Acting loop (Thought → Action → Observation). Tools:
  | Tool | Description |
  |---|---|
  | `search(query)` | Search the RAG knowledge base |
  | `web_search(query)` | Search the internet via DuckDuckGo |
  | `web_get(url)` | Extract content from a specific web page |
  | `read_file(path)` | Read a file from the filesystem |
  | `list_files(directory)` | List files in a directory |
  | `calculate(expression)` | Evaluate a math expression |
  | `system_status()` | Check current system health |
  | `conclude(answer)` | Provide the final answer |
  Web search via DuckDuckGo (no API key). Results stored back in RAG for continuous learning.
- **Adaptive Learning Framework (`agents/adaptive_learning.py`)**: Shared self-learning module. Tracks all LLM interactions, errors (with frequency), per-model response metrics, prompt effectiveness, and learned patterns. Generates self-assessment reports with actionable recommendations.
- **Telegram Commands**: `/health` (system diagnostics), `/report` (AI self-assessment), `/react <goal>` (reasoning agent), `/rag <query>` (semantic search), `/rag_index` (index codebase).
- **Workspace Tools**:
  | Tool | Description |
  |---|---|
  | `ws_report()` | Full workspace status report |
  | `ws_read_main(module, file)` | Read main codebase file (read-only) |
  | `ws_list_main(module)` | List main codebase module files |
  | `ws_web_search(query)` | Workspace-integrated web search |
  | `ws_web_get(url)` | Workspace-integrated content extraction |
- **Test Suite (`test_full_system.py`)**: 36 comprehensive tests covering all components. 36/36 passed.

#### Optimized
- **LLM Response Time**: 180s → 10s (18x improvement). Root cause: Ollama starvation from concurrent processes + blocking system checks in hot path.
- **Concurrency Gate**: Added `threading.Semaphore(2)` to prevent multiple agents from overwhelming Ollama.
- **Adaptive Model Routing**: LLM service automatically switches to lighter models (llama3.2:1b/3b) when system is under load.
- **Cached System Status**: `quick_status()` now returns from 30s cache in 0ms instead of re-probing (was 6,000ms per call).
- **Non-blocking CPU Check**: `psutil.cpu_percent(interval=0)` in fast mode instead of `interval=1` (saved 1s per call).
- **Network Check Removed from Hot Path**: Google ping only runs in background monitor, not on every LLM request.

#### Fixed
- **Ollama Starvation**: Multiple Python processes (smart_extract, doc_bridge, bot) were all hitting Ollama simultaneously with no rate limiting.
- **Timeout Starvation**: Reduced default timeout from 300s to adaptive values (180s optimal → 30s critical). Fail fast instead of hanging.

---

### [2026-02-27] - Multi-Agent System & Documentation
#### Added
- **Multi-Agent System (`core/multi_agent.py`)**: Implemented a thread-safe blackboard system for collaborative reasoning.
- **Agent Profiles (`agents/profiles/*.md`)**: Created distinct personalities (souls) for Orchestrator, Researcher, Developer, and Critic.
- **Session Logging**: All Multi-Agent conversations are now persistently saved to `logs/sessions/` for future reference and self-improvement.
- **Telegram Control**: Added the `🤖 Multi-Agent Task` command to the Telegram bot, allowing remote execution of collaborative agent sessions.
- **Sequential LLM Locking**: Added a mutex `lock` to `MultiAgentSystem` to prevent local LLM resource exhaustion and "stampede" timeouts.
- **Turn-Based Test Script (`scripts/test_decision.py`)**: A way to verify complex inter-agent decisions reliably.
- **API Indexing (`scripts/index_docs.py`)**: Automatically indexes 153 scraped API endpoints into the Vector Store.

#### Optimized
- **LLM Service (`services/llm_service.py`)**: Increased timeouts to 300s and reduced token prediction count to 400 for faster/more stable local execution.
- **Vector Store (`memory/vector_store.py`)**: Replaced manual cosine calculations with **Numpy** for near-instant search results.
- **WebDriver (`core/webdriver_utils.py`)**: Centralized optimized Chrome drivers with image/extension blocking to save CPU/RAM.

#### Fixed
- **Multi-Agent Imports**: Fixed missing `os`, `json`, and `random` imports causing session crashes.
- **Agent Loop Deadlocks**: Fixed broadcast queue logic where agents were consuming messages from each other.

---

### [2026-02-26] - Performance & Bot Reliability
#### Added
- **LLM Caching**: Persistent file-based cache for LLM responses and embeddings to save local hardware cycles.
- **Bot Failover**: Added `BotSelector` in `telegram_service` to automatically switch tokens on 409 Conflict errors.
### 🛠️ Strategic Task Detection
The `llm_service` automatically detects intents. 
- **Coding Task**: Detected by keywords like `python, class, def, function, bug, code, unittest`. Routes to `CODING_MODEL`.
- **Research Task**: Detected by keywords like `market, trend, analyze, comparison, valuation, forecast`. Routes to `RESEARCH_MODEL`.
- **General Reason**: Routes to `ANALYSIS_MODEL`.

#### Optimized
- **Log Reading**: Switched to byte-level seeking in `handle_status` to view large logs without loading the whole file into RAM.

---

### Reason for Changes
The move to a **Multi-Agent** structure was done to allow complex task handling (like writing code based on documentation) which a single prompt cannot reliably do. The **sequential locking** was introduced specifically because the local machine (16GB RAM) struggled with 4 simultaneous LLM calls. The **Markdown Profiles** were added to give the system "personality" and make it easier to refine agent behavior without editing Python code.
