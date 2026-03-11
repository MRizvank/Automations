# 🌊 Relay: The Autonomous Intelligence Engine (v4.0)
**Finite State Orchestration. System Reliability Governor. Universal Web Intelligence.**

---

## 🚀 The Vision
**Relay v4.0 "Mission Control"** is a professional-grade automation ecosystem that transforms local hardware into a high-performance command center. By enforcing a strict **Finite State Machine (FSM)** for orchestration and a **Reliability Governor** for system health, Relay bridges the gap between raw LLM reasoning and production-ready business automation.

[![Dashboard Preview](https://img.shields.io/badge/Dashboard-v4.0-818cf8?style=for-the-badge)](http://localhost:8000)
[![Memory Status](https://img.shields.io/badge/Memory-Vectorized-34d399?style=for-the-badge)](ARCHITECTURE_INTELLIGENCE.md)
[![Reliability](https://img.shields.io/badge/Reliability-Governor-fbbf24?style=for-the-badge)](CHANGELOG.md)

---

## 🧠 Core Capabilities (v3.2.7)

### 🤖 1. FSM Multi-Agent Team (MAS)
Relay's intelligence is organized into a strict execution pipeline:
- **INIT → DEVELOP → TEST → STAGE → REVIEW → PROMOTE → REPORT**
- **Specialized Roles**: Orchestrator, Researcher, Developer, and Critic collaborate via a thread-safe blackboard.

### 🛡️ 2. System Reliability Governor
A dedicated "Guardian" layer ensures zero unhandled crashes:
- **Circuit Breakers**: Prevents cascading failures in LLM or Web APIs.
- **Iteration Guards**: Stops infinite loops in agent reasoning chains.
- **Pulse-Check Automation**: Talktime automation now dynamically monitors server timestamps, replacing blind sleeps with real-time responsiveness.

### 🌐 3. Universal Web Intelligence (Protocol v1.1)
A hardened, tier-based research engine:
1. **Query Refinement**: Auto-expands searches for maximum technical signal.
2. **Relevance Filtering**: Rejects results below score 6 (0-10 scale).
3. **800-Char Validation**: Treats thin/dummy pages as invalid signals.
4. **Structured Summerization**: Produces standardized Technical Breakdowns.

### 🖥️ 4. Operator Command Center
A professional-grade **v4.0 Dashboard** and Telegram Bot:
- **Mission State Indicator**: Track FSM progress in real-time.
- **Telemetry Panel**: View LLM Latency, Token Usage, and RAG status.
- **Streamlined Telegram**: Grouped menu with dedicated **🧠 Persona** and **🤖 Model** selection for granular AI control.
- **On-the-fly Specialization**: Switch between Orchestrator, Developer, and Researcher personas in a single tap.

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

### 🎭 FSM Specialization
Relay v4.0 organizes agents into a **Finite State Machine (FSM)**:
- **Orchestrator** (PRIMARY_MODEL): Leads INIT, REVIEW, and REPORT stages.
- **Researcher** (RESEARCH_MODEL): Drives the DEVELOP stage with Universal Web Protocol v1.1.
- **Developer** (CODING_MODEL): Executes TEST and STAGE tasks in the `./teams/` sandbox.
- **Critic** (REASONING_MODEL): Handles the PROMOTE stage with security auditing.

---

## 📖 Deep Dives
- [DASHBOARD_DOCS.md](DASHBOARD_DOCS.md) — Web UI & Operator Panel (v3.2.7)
- [ARCHITECTURE_INTELLIGENCE.md](ARCHITECTURE_INTELLIGENCE.md) — 🧠 AI & RAG Engine Technical Specs
- [WORKSPACE_DOCS.md](WORKSPACE_DOCS.md) — 🏗️ Agent Feature Engineering & Sandbox Guide
- [CHANGELOG.md](CHANGELOG.md) — Full Version History & Bug Fixes

---
**Relay** is not just a tool — it's a self-improving team of virtual experts working for you 24/7.
