# StudioAI Architecture

StudioAI is structured as an AI-native software engineering platform with a layered, plugin-first architecture.

```
StudioAI
├── CLI (apps/cli)
├── Core Engine (packages/core)
├── Workflow Engine (packages/workflows)
├── Agent Engine (packages/agents)
├── Provider Engine (packages/providers)
├── Knowledge Engine (packages/knowledge)
├── Memory Engine (packages/memory)
├── Context Engine (packages/core)
├── Tool Engine (packages/tools)
├── Plugin Engine (packages/plugins & plugins/)
└── Dashboard (apps/dashboard)
```

## Layer Responsibilities

- **Apps (`apps/`)**: User-facing entrypoints (CLI, Web Dashboard).
- **Packages (`packages/`)**: Reusable modular core libraries.
- **Plugins (`plugins/`)**: Dynamic extensions for custom tools, providers, indexers, and exporters.
