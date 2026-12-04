from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version_expoe_campos_basicos():
    response = client.get("/version")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"app", "environment", "version"}
