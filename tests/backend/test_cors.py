from backend.app.core.config import settings


def test_allowed_origin(client):
    response = client.get("/api/v1/health", headers={"Origin": settings.frontend_url})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == settings.frontend_url


def test_disallowed_origin(client):
    response = client.get("/api/v1/health", headers={"Origin": "https://unauthorized.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_allowed_preflight_request(client):
    response = client.options("/api/v1/health", headers={"Origin": settings.frontend_url, "Access-Control-Request-Method": "GET"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == settings.frontend_url


def test_disallowed_preflight_request(client):
    response = client.options("/api/v1/health", headers={"Origin": "https://unauthorized.example", "Access-Control-Request-Method": "GET"})

    assert response.status_code == 400


def test_cors_credentials(client):
    response = client.get("/api/v1/health", headers={"Origin": settings.frontend_url})

    assert response.headers["access-control-allow-credentials"] == "true"
