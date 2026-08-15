# StudioAI Production OS — Architecture & Migration Guide

## 0. True Unreal Game Content Production System

**Critical rule:** Fix the Unreal content pipeline before adding more gameplay systems.

StudioAI distinguishes four output layers — only **VERIFIED** counts toward milestone progress:

| Layer | Examples | Counts? |
|-------|----------|---------|
| DESIGN | GDD, specs, registries | No |
| SOURCE | C++, FBX, GLB, PNG, staging files | No |
| UNREAL | Real `.uasset`, Blueprints, maps (via Editor) | Partial |
| VERIFIED | Ground-truth confirmed in Unreal project | **Yes** |

Canonical spec: `packages/domain/content_production_architecture.py`  
API: `GET /api/v3/production-os/content-architecture`  
Dashboard: **Documentation** + **Asset Studio**

Pipeline: Game Design → Feature Spec → Dependency Analysis → **Asset Manifest** → Generate Source → Validate → Import → Create UAssets → Blueprints → Wire → Build → Test → Visual Validation → Production Ready

Unreal bridge: StudioAI must **not** fabricate `.uasset` files — commands queue to `.studioai/unreal_commands/` and the UE plugin (`plugins/StudioAI/Content/Python/command_processor.py`) executes in Editor.

## 1. Navigation Map

```
StudioAI Production OS
├── Command Center          → /api/v3/production-os/command-center
├── Production Roadmap      → /api/v3/production-os/roadmap
├── Current Phase           → /api/v3/production-os/current-phase
├── Game                    → production_registry.GAME_SECTIONS
├── World                   → production_registry.WORLD_SECTIONS
├── Features                → /api/v1/features + VerifiedFeatureFactory
├── Assets (Asset Studio)   → /api/v3/production-os/assets
├── AI Studio               → /api/v3/production-os/ai-studio
├── Production Pipeline     → /api/v3/production-os/pipeline
├── Unreal Engine           → /api/v3/production-os/unreal
├── QA & Validation         → /api/v3/production-os/qa
├── Production Reports      → /api/v3/production-os/reports
├── Documentation           → docs/, Production/
└── Settings                → config/project.yaml
```

## 2. Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Dashboard SPA (apps/dashboard/)                            │
│  14 views · Command Center default · lazy API fetch         │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP v1 / v2 / v3
┌──────────────────────────▼──────────────────────────────────┐
│  packages/infrastructure/web/server.py                      │
│  Existing v1/v2/v3 endpoints preserved                      │
│  + /api/v3/production-os/*                                  │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  ProductionOSCoordinator (NEW — composes, does not replace) │
│  ├── ProductionRoadmap                                      │
│  ├── VerifiedFeatureFactory → AssetProductionEngine         │
│  ├── UnrealVerificationEngine → UnrealGroundTruthScanner    │
│  ├── NextActionEngine                                       │
│  ├── PlayerExperienceTracker                                │
│  └── CapabilityRegistry                                     │
└─────────────────────────────────────────────────────────────┘
```

## 3. Data Model

| Model | File | Storage |
|-------|------|---------|
| `RoadmapPhase` | `domain/production_roadmap.py` | `.studioai/production_roadmap.json` |
| `FeatureManifest` | `domain/asset_manifest.py` | `.studioai/manifests/{name}.json` |
| `AssetStudioStage` | `domain/asset_pipeline_stages.py` | In-memory / asset registry |
| `PlayerExperienceStep` | `domain/player_experience.py` | In-memory |
| `CommandCenterSnapshot` | `application/production_os_coordinator.py` | Computed |
| `UnrealVerificationReport` | `application/unreal_verification_engine.py` | Computed |

## 4. Phase / Gate Model

14 master phases defined in `MASTER_PHASES` (`production_roadmap.py`).

**Gate rule:** `RoadmapPhase.can_complete()` returns `True` only when:
- No blockers
- `verified_completion_pct >= 100` OR exit criteria met
- Not in `BLOCKED` status

**Approval:** `POST /api/v3/production-os/phase/{id}/approve` — fails if gate not satisfied.

Wraps existing `phase_manager.PhaseGateManager` when importable (no duplication).

## 5. Existing Feature Migration Map

| Existing Module | Production OS Role | Changed? |
|-----------------|-------------------|----------|
| `phase_manager.py` | Synced into ProductionRoadmap | Wrapped, not replaced |
| `phase_gate_manager.py` | Gate IDs referenced in docs | Unchanged |
| `asset_studio.py` | Extended by `asset_pipeline_stages.py` | Extended |
| `asset_manifest.py` | Asset Studio manifests | Unchanged |
| `asset_production_engine.py` | Assets view, generate missing | Unchanged |
| `verified_feature_factory.py` | Feature build pipeline | Unchanged |
| `unreal_ground_truth.py` | Base for verification engine | Extended |
| `vertical_slice.py` | Colaba milestone, next action deps | Unchanged |
| `capability_registry.py` | AI Studio providers | Unchanged |
| `server.py` v1/v2/v3 | All preserved + production-os routes | Extended |
| Old dashboard panels | Moved to dedicated views | Restructured UI only |

## 6. API Changes

**New endpoints (additive only):**

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v3/production-os/navigation` | 14-section nav map |
| GET | `/api/v3/production-os/command-center` | Condensed command center |
| GET | `/api/v3/production-os/roadmap` | 14-phase roadmap |
| GET | `/api/v3/production-os/current-phase` | Active phase detail |
| GET | `/api/v3/production-os/next-action` | AI Producer recommendation |
| GET | `/api/v3/production-os/reports` | Production reports |
| GET | `/api/v3/production-os/assets` | Asset studio + slice |
| GET | `/api/v3/production-os/qa` | QA verification |
| GET | `/api/v3/production-os/unreal` | Unreal verification |
| GET | `/api/v3/production-os/ai-studio` | AI studio summary |
| GET | `/api/v3/production-os/pipeline` | Pipeline tools |
| GET | `/api/v3/production-os/player-experience` | Player journey |
| POST | `/api/v3/production-os/phase/{id}/approve` | Phase gate approval |
| GET | `/api/v3/production-os/stage-report` | Truth report: built / unreal / failed / next |
| GET | `/api/v3/production-os/activity` | Persistent live activity log |
| POST | `/api/v3/production-os/backup` | Create checkpoint before major changes |
| GET | `/api/v3/production-os/progress` | Planned vs verified progress |
| GET | `/api/v3/production-os/colaba-playable` | Spec §22 minimum playable checklist |
| GET | `/api/v3/production-os/phase-gate` | Vertical slice exit criteria evaluation |
| POST | `/api/v3/production-os/nl-create` | Natural language → manifest → generate |
| GET | `/api/v3/production-os/acceptance-tests` | Spec §61 — 20 acceptance criteria |

**Modified (delegates to real data):**
- `GET /api/v3/pipeline/command-center` → now uses ProductionOSCoordinator
- `GET /api/v3/unreal/reality-check` → uses ground truth (from prior work)

**Unchanged:** All `/api/v1/*`, `/api/v2/production/*`, other `/api/v3/*`.

## 7. Unreal Integration Changes

No breaking changes. Extended verification categories in `UnrealVerificationEngine`:
- Assets, Maps, Blueprints, Materials, Meshes, AI, C++ Compilation, Unreal Integration
- Runtime checks (Collision, Nav, World Partition) flagged as "Requires Unreal Editor"

Command queue (`.studioai/unreal_commands/`) unchanged.

## 8. Database / Storage Changes

| Path | Purpose | New? |
|------|---------|------|
| `.studioai/production_roadmap.json` | Phase state persistence | Yes |
| `.studioai/manifests/` | Feature manifests | Existing |
| `.studioai/unreal_commands/` | UE bridge queue | Existing |
| `.studioai/staging/` | DCC output | Existing |
| `.studioai/activity_log.json` | Live production activity | Yes |
| `.studioai/backups/` | Checkpoints before generate/build | Yes |
| `config/project.yaml` | Project settings | Extended |

No SQL database. JSON file persistence only.

## 9. Test Plan

```bash
# Production OS tests
pytest tests/test_production_os.py -v

# Existing tests (must still pass)
pytest tests/test_asset_manifest.py tests/test_asset_production_engine.py -v
```

Test coverage:
- Roadmap init (14 phases)
- Phase gate blocking
- Next action engine (dependency blocking)
- Command center snapshot
- Navigation registry
- Player experience flow
- Asset pipeline stages

## 10. Migration Plan

### Phase A (Complete — this increment)
- [x] ProductionRoadmap domain model + persistence
- [x] ProductionOSCoordinator
- [x] NextActionEngine
- [x] UnrealVerificationEngine
- [x] Dashboard SPA with 14 nav sections
- [x] Production OS API endpoints
- [x] Command Center condensed (no stacked panels)

### Phase B (Next)
- [ ] Wire phase_manager sync bidirectionally
- [ ] Player experience step verification against Unreal widgets
- [ ] Production Reports charts (time, storage, tokens)
- [ ] Role-based views (producer vs programmer vs artist)
- [ ] Real-time WebSocket updates for queue/phase changes

### Phase C (Future)
- [ ] Automated phase gate evaluation from Unreal automation tests
- [ ] AI Producer LLM-backed reasoning (currently rule-based)
- [ ] Full MMR production unlock after Colaba gate passes

### Rollback
All changes are additive. To revert UI: restore previous `apps/dashboard/index.html` from git.
API v1/v2 unchanged. Production OS routes can be ignored by clients.
