"""
test_health.py
──────────────
Phase 1 smoke test.
Checks that the server starts and the /health endpoint responds correctly.
Run with:  pytest tests/test_health.py -v
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    """The /health endpoint should return 200 and status 'ok'."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "app" in data
