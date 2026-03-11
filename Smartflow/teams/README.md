# 🏗️ Agent Development Workspace

This is the **sandbox/staging area** for the Multi-Agent System.

## Directory Structure
- `features/` — New feature modules being developed
- `tests/` — Test scripts written by agents
- `staging/` — Code ready for review & promotion to main
- `logs/` — Build & test logs
- `builds/` — Build artifacts and reports

## Workflow
1. **Develop** → Write code in `features/`
2. **Test** → Write & run tests in `tests/`
3. **Stage** → Move passing code to `staging/`
4. **Review** → Critic agent reviews staged code
5. **Promote** → Move approved code to `core/`, `services/`, etc.

Agents have **full CRUD access** within this workspace.
