"""
Tests for FastAPI Web Server endpoints.
"""

import pytest

try:
    from fastapi.testclient import TestClient

    from packages.infrastructure.web.server import app

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


@pytest.mark.skipif(not FASTAPI_AVAILABLE, reason="fastapi not installed in runtime environment")
def test_web_server_endpoints():
    client = TestClient(app)

    res_health = client.get("/api/v1/health")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "healthy"

    res_prov = client.get("/api/v1/providers")
    assert res_prov.status_code == 200
    assert len(res_prov.json()) >= 5
