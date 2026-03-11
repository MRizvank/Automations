
# 🖥️ Relay Operator Dashboard — Developer Guide (v4.0)
**Real-Time Multi-Agent Orchestration. System Health Telemetry. Autonomous Engineering.**

---

## 📖 Overview
The **Relay Operator Dashboard** is the command-and-control center for the entire v3.2.7 ecosystem. It provides a visual layer over the local agents (Orchestrator, Researcher, Developer, Critic) and the underlying **Reliability Governor**.

---

## ⚡ Key Features (v3.2.7)

### 🌍 1. Universal Web Intelligence
- **RAG Background Indexing**: Every web search finding is indexed in the background without blocking the UI.
- **Three-Tier Fallback Search**: Automatic Failover from Native snippets to Selenium Browser or Static HTML scraping.
- **Live Search Ingestion**: Monitor real-time extraction results from 10,000 character context windows.

### 🤖 2. Multi-Agent Collaboration Panel
- **Agent Roles**: Monitor the status of the **Orchestrator, Researcher, Developer, and Critic** in real-time.
- **Terminal Control**: Issue commands like `/mas <goal>` to initiate collaborative software development missions.
- **Session History**: Deep-dive into past agent missions by clicking on the mission archives. Inspecting a session instantly stops the live stream to perform an audit.

### 🩺 3. Reliability Governor & Telemetry
- **Adaptive Performance Tiers**:
  - **🟢 Optimal**: Full speed, multiple concurrent LLM calls.
  - **🟡 Moderate**: Reduced concurrency, prioritized model selection.
  - **🔴 Critical**: System auto-purges caches and pauses worker loops to recover stability.
- **Model Hot-Swapping**: Switch between `Qwen2.5`, `Llama3.2`, or `Phi` family models on-the-fly via the selection dropdown.

---

## 🛠️ Usage Instructions

### Starting the Dashboard
The dashboard starts automatically when you run the bot in its primary mode:
```powershell
python main.py --mode bot
```
Access the panel locally at: **[http://localhost:8000](http://localhost:8000)**

### Common Operator Commands
| Command | Action |
| :--- | :--- |
| `/mas <your goal>` | Start a professional multi-agent mission. |
| `/mas_stop` | Force-terminate the active agent session. |
| `/sys_clean` | Cleanup background (orphaned) Chrome/Chromedriver processes and stop agents. |
| `/rag <query>` | Direct semantic search in indexed documentation. |

---

## 🧹 Resource Management
For 100% stable operation at **45% idle memory load**:
1. **Purge Browser Orphans**: Use **`/sys_clean`** if you see high RAM usage after heavy web searching.
2. **Session Cleanup**: The system automatically archives session logs to `logs/sessions/`. Manually delete these via the "Delete Log" icon in the dashboard history to free up disk space.

---
*Relay Dashboard: Built for Speed. Hardened for Reliability.*
