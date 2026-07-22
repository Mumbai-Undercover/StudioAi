# StudioAI v1.0

> **AI-Native Feature Engineering & Software Orchestration Operating System**

StudioAI is an extensible AI Development Operating System designed to coordinate multiple AI engines (`ChatGPT`, `Claude`, `Gemini`, `Groq`, `Ollama`, `DeepSeek`, `Qwen`, `HuggingFace`), project knowledge graphs, developer tools, and workflow pipelines to automate software engineering and game development end-to-end.

---

## 🏗️ Platform Architecture

```
                                  +-----------------------+
                                  |   Web Dashboard UI /  |
                                  |   Unreal Engine UE5   |
                                  +-----------+-----------+
                                              |
                                              v (FastAPI / WebSockets / MCP JSON-RPC)
+-----------------------------------------------------------------------------------+
| StudioAI Core Orchestration Engine                                                |
|                                                                                   |
|  +--------------------+     +---------------------+     +----------------------+  |
|  | StateManager       | --> | FeatureOrchestrator | --> | CapabilityRegistry   |  |
|  | (Single Source)    |     | (Pipeline Lifecycle)|     | (Cost/Speed Scoring) |  |
|  +--------------------+     +---------------------+     +----------------------+  |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | Specialized Agent Pool                                                      |  |
|  | [Architect] [Researcher] [Coder] [Reviewer] [Tester] [Documenter] [Planner]   |  |
|  +-----------------------------------------------------------------------------+  |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | Circuit Breaker & Provider Health Manager                                   |  |
|  | (Automatic Failover: OpenAI -> Gemini -> Groq -> Ollama)                     |  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
```

---

## 🔄 Feature Execution Sequence Diagram

```
User (CLI / Web)      FeatureOrchestrator        Specialized Agents         AI Providers          Git / GitHub
      |                         |                         |                       |                     |
      |-- studio-ai run -------->                         |                       |                     |
      |   "Police AI"           |-- 1. Research ----------->                      |                     |
      |                         |                         |-- Call Provider ------>                     |
      |                         |                         |<-- Markdown RFC -------                     |
      |                         |-- 2. Code Scaffolding -->                       |                     |
      |                         |                         |-- Call Provider ------>                     |
      |                         |                         |<-- C++ Code -----------                     |
      |                         |-- 3. Code Review ------->                       |                     |
      |                         |                         |-- Call Provider ------>                     |
      |                         |                         |<-- Verdict PASSED -----                     |
      |                         |-- 4. Commit & PR ----------------------------------------------------->|
      |<-- Feature Completed ---|                                                                       |
```

---

## 🛠️ Guides & Manuals

### 🔌 Plugin Development Guide
Plugins declare a self-describing `plugin.yaml` manifest under `plugins/<name>/`:
```yaml
name: unreal
version: 1.0.0
author: Mumbai-Undercover
capabilities:
  - build
  - cook
  - generate_npc
requires:
  - filesystem
  - shell
```

### 🤖 Provider Implementation Guide
Custom AI providers inherit from `AIProvider` base class in `packages.providers.base`:
```python
from packages.providers.base import AIProvider

class CustomProvider(AIProvider):
    name = "CustomAI"
    def generate(self, prompt: str, **kwargs) -> str:
        return "Response from CustomAI"
```

### 🛠️ Tool Implementation Guide
Tools inherit from `BaseTool` in `packages.infrastructure.tools.base`:
```python
from packages.infrastructure.tools.base import BaseTool

class CustomTool(BaseTool):
    name = "CustomTool"
    description = "Description of custom tool"
    def execute(self, action: str, **kwargs) -> Any:
        return True
```

### 🌐 REST & WebSocket API Documentation
Start the Web API server:
```powershell
python -m uvicorn packages.infrastructure.web.server:app --port 8000
```
- **Health Check**: `GET http://127.0.0.1:8000/api/v1/health`
- **Active Features**: `GET http://127.0.0.1:8000/api/v1/features`
- **Providers Matrix**: `GET http://127.0.0.1:8000/api/v1/providers`
- **Live Stream**: `WS ws://127.0.0.1:8000/api/v1/ws`

---

## 📂 Repository Layout

```
studio-ai/
├── apps/cli/                 # User-facing Typer CLI suite
├── packages/
│   ├── agents/               # Architect, Researcher, Coder, Reviewer, Tester, Documenter, Planner
│   ├── providers/            # OpenAI, Gemini, Claude, Ollama, Groq, DeepSeek, Qwen, HuggingFace
│   ├── tools/                # Filesystem, Git, GitHub, Shell, Python, Docker, Unreal Engine
│   ├── knowledge/            # Incremental indexer, SHA-256 cache, BM25/TF-IDF search
│   ├── memory/               # SQLite project memory, decision logs, conversation history
│   ├── core/                 # StateManager, Sandbox, CircuitBreaker, Container, Config
│   └── application/          # FeatureOrchestrator, CapabilityRegistry, Scheduler, SessionManager
├── plugins/StudioAI/         # Unreal Engine 5 C++ & Python Plugin Scaffold
├── tests/                    # 52 unit & integration test suites
└── README.md
```

---

## 🧪 Verification & QA

```bash
# Run pytest test suite
pytest -v --cov=packages --cov=apps

# Run static type check
mypy apps packages

# Format code with Ruff
ruff format .
```

---

## 📄 License

[MIT](LICENSE)
