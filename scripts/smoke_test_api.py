"""Smoke test Production OS API endpoints."""

from __future__ import annotations

import json
import sys

from fastapi.testclient import TestClient

from packages.infrastructure.web.server import app

ENDPOINTS: list[tuple[str, str, int]] = [
    ("GET", "/api/v1/health", 200),
    ("GET", "/api/v3/production-os/navigation", 200),
    ("GET", "/api/v3/production-os/command-center", 200),
    ("GET", "/api/v3/production-os/workflow", 200),
    ("GET", "/api/v3/production-os/producer-workspace", 200),
    ("GET", "/api/v3/production-os/pipeline-workspace", 200),
    ("GET", "/api/v3/production-os/ai-studio-workspace", 200),
    ("GET", "/api/v3/production-os/game-workspace", 200),
    ("GET", "/api/v3/production-os/world-workspace", 200),
    ("GET", "/api/v3/production-os/player-experience", 200),
    ("GET", "/api/v3/production-os/roadmap", 200),
    ("GET", "/api/v3/production-os/flow", 200),
    ("GET", "/api/v3/production-os/current-phase", 200),
    ("GET", "/api/v3/production-os/next-action", 200),
    ("GET", "/api/v3/production-os/overview", 200),
    ("GET", "/api/v3/production-os/acceptance-tests", 200),
    ("GET", "/api/v3/production-os/phase-gate", 200),
    ("GET", "/api/v3/production-os/progress", 200),
    ("GET", "/api/v3/production-os/colaba-playable", 200),
    ("GET", "/api/v2/unreal/queue-stats", 200),
    ("GET", "/dashboard", 200),
]


def main() -> int:
    client = TestClient(app)
    failures: list[str] = []

    for method, path, expected in ENDPOINTS:
        res = client.get(path) if method == "GET" else client.post(path)
        if res.status_code != expected:
            failures.append(f"{method} {path} → {res.status_code} (expected {expected})")
            continue
        try:
            if path.startswith("/api/") and path != "/dashboard":
                res.json()
        except json.JSONDecodeError:
            failures.append(f"{method} {path} → invalid JSON")

    # Structural checks
    nav = client.get("/api/v3/production-os/navigation").json()
    if len(nav.get("main_nav", [])) != 15:
        failures.append(f"navigation: expected 15 nav items, got {len(nav.get('main_nav', []))}")

    workflow = client.get("/api/v3/production-os/workflow").json()
    if len(workflow.get("feature_pipeline", {}).get("stages", [])) != 9:
        failures.append("workflow: expected 9 feature stages")

    producer = client.get("/api/v3/production-os/producer-workspace").json()
    if len(producer.get("modules", [])) != 10:
        failures.append(f"producer: expected 10 modules, got {len(producer.get('modules', []))}")

    cc = client.get("/api/v3/production-os/command-center").json()
    if "next_action" not in cc:
        failures.append("command-center: missing next_action")

    if failures:
        print("SMOKE TEST FAILED:")
        for f in failures:
            print(f"  ✗ {f}")
        return 1

    print(f"SMOKE TEST PASSED: {len(ENDPOINTS)} endpoints OK")
    print(f"  Nav sections: {len(nav['main_nav'])}")
    print(f"  Workflow active: {workflow.get('active_node_id')}")
    print(f"  Producer modules: {len(producer['modules'])}")
    print(f"  Verified progress: {cc.get('overall_verified_progress_pct')}%")
    print(f"  Next action: {cc['next_action'].get('title')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
