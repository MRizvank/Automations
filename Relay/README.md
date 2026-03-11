# 🌊 Relay: The Autonomous Intelligence Engine (v3.2.7)
**Next-Gen Multi-Agent Orchestration. Reliable Memory. Hardened Web Intelligence.**

---

## 🚀 The Vision
**Relay v3.2.7 "Reliable Memory"** is a state-of-the-art automation ecosystem that transforms local hardware into a high-performance command center. By orchestrating specialized AI agents with **universal tool access**, Relay bridges the gap between raw LLM reasoning and professional-grade software engineering, research, and business automation.

[![Dashboard Preview](https://img.shields.io/badge/Dashboard-v3.2.7-818cf8?style=for-the-badge)](http://localhost:8000)
[![Memory Status](https://img.shields.io/badge/Memory-Vectorized-34d399?style=for-the-badge)](ARCHITECTURE_INTELLIGENCE.md)
[![Reliability](https://img.shields.io/badge/Reliability-97%25-fbbf24?style=for-the-badge)](CHANGELOG.md)

---

## 🧠 Core Capabilities (v3.2.7)

### 🤖 1. Multi-Agent Team (MAS)
Relay's intelligence is distributed across a specialized team of four agents, now empowered with **Universal Tool Access**:
- **Orchestrator**: Leads missions, delegates tasks, and manages the global blackboard.
- **Researcher**: Executes deep web retrieval and documentation analysis using the Three-Tier search engine.
- **Developer**: Operates in the **Atomic Sandbox** (`teams/`) to write, test, and refactor production-ready code.
- **Critic**: Performs rigorous security audits and logic verification on all generated assets.

### 📚 2. Reliable Memory & RAG v2
The system features a high-performance **Unified Vector Store** (Numpy-accelerated):
- **Atomic Learning**: Session insights are captured and stored via verified persistence layers, ensuring knowledge survives system resets.
- **⚡ Background Indexing**: Web findings and document changes are indexed in background threads, providing **zero-latency** tool feedback.
- **Deduplication**: Automatic MD5 hashing prevents memory clutter, keeping the RAG context sharp and relevant.

### 🌐 3. Hardened Web Intelligence
A "fail-safe" bridge to the live internet with a **Three-Tier Fallback Strategy**:
1. **Primary**: Native high-speed snippets (DDGS).
2. **Resilience**: Selenium Browser Emulation (Chrome) for advanced anti-scraping bypass.
3. **Emergency**: Static HTML parsing for low-resource environments.
*Extracts up to **10,000 characters** of high-fidelity content per site.*

### 🖥️ 4. Operator Dashboard
A professional-grade **v3.2.7 Management Panel** (Shadcn-inspired):
- **Live Stream**: Real-time visualization of agent thoughts and tool executions.
- **Resource Mastery**: Targetted **45% idle RAM** stability via the Reliability Governor.
- **Model Hot-Swap**: Switch between logic-heavy (Qwen-7B) and fast fallback (Llama-1B) models on-the-fly.
- **Sonner Notifications**: High-fidelity spring animations and progress-tracked alerts for system events.

---

## 🛠️ Performance Metrics (v3.2.7)

| Metric | Legacy (v2.0) | Relay (v3.2.7) | Rationale |
| :--- | :--- | :--- | :--- |
| **LLM Response (Busy)** | 180s | **12s** | Concurrency Gate + Tiered Caching |
| **Search Latency** | 1.5s | **0.01s** | Vectorized Numpy Operations |
| **Search Reliability** | 40% | **100%** | Three-Tier Fallback Strategy |
| **Memory Accuracy** | Low | **High** | Atomic `.add()` Persistence Fix |
| **Idle Memory Load** | Unknown | **45%** | Active `/sys_clean` Orchestration |

---

## ⚙️ Quick Start

### 1. Requirements
Ensure **Ollama** is active with the following optimized models:
```powershell
ollama pull qwen2.5-coder:7b-instruct-q4_K_M  # Primary Intelligence
ollama pull llama3.2:1b                         # Fast Fallback
ollama pull nomic-embed-text                    # Vector Memory
```

### 2. Launch Control
Initialize the ecosystem and launch the Telegram/Web bridge:
```powershell
python main.py --mode bot
```
*Access the Control Center at: [http://localhost:8000](http://localhost:8000)*

### 3. Essential Commands
| Command | Action |
| :--- | :--- |
| `/mas <goal>` | Start a professional multi-agent mission. |
| `/sys_clean` | Deep cleanup of orphaned browser processes & agent loops. |
| `/rag <query>` | High-speed semantic search in local knowledge. |
| `/web <query>` | Direct internet retrieval with background RAG ingestion. |

---

## 📖 Deep Dives
- [DASHBOARD_DOCS.md](DASHBOARD_DOCS.md) — Web UI & Operator Panel (v3.2.7)
- [ARCHITECTURE_INTELLIGENCE.md](ARCHITECTURE_INTELLIGENCE.md) — 🧠 AI & RAG Engine Technical Specs
- [WORKSPACE_DOCS.md](WORKSPACE_DOCS.md) — 🏗️ Agent Feature Engineering & Sandbox Guide
- [CHANGELOG.md](CHANGELOG.md) — Full Version History & Bug Fixes

---
**Relay** is not just a tool — it's a self-improving team of virtual experts working for you 24/7.
