from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_cors_preflight_allowed_origin():
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_get_allowed_origin():
    response = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_disallows_unauthorized_origin():
    response = client.get(
        "/api/health",
        headers={"Origin": "http://malicious-site.com"},
    )
    assert response.status_code == 200
    # For disallowed origin, CORS middleware does not set Access-Control-Allow-Origin
    assert response.headers.get("access-control-allow-origin") is None

