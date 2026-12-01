from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check_returns_200():
    response = client.get("/api/health")
    assert response.status_code == 200


def test_health_check_payload():
    response = client.get("/api/health")
    data = response.json()
    assert data["status"] == "ok"
    assert data["application"] == "AI-Powered Steganography Platform"
    assert data["version"] == "1.0.0"


def test_root_endpoint_returns_200():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"

