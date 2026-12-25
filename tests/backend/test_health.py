from unittest.mock import Mock
from sqlalchemy.exc import OperationalError
from backend.app.core.config import settings
from backend.app.api.v1.endpoints import health


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "HospitalEquip"
    assert response.json()["status"] == "running"
    assert response.json()["version"] == "0.1.0"


def test_application_health(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["application"] == settings.app_name


def test_database_health(client):
    response = client.get("/api/v1/health/database")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == settings.db_test_name
    assert response.json()["user"] == settings.db_user


def test_database_unavailable(client, monkeypatch):
    mock_engine = Mock()
    mock_engine.connect.side_effect = OperationalError("SELECT 1", None, Exception("Connection unavailable"))

    monkeypatch.setattr(health, "engine", mock_engine)

    response = client.get("/api/v1/health/database")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database connection unavailable"


def test_invalid_endpoint(client):
    response = client.get("/api/v1/nonexistent")

    assert response.status_code == 404


def test_invalid_http_method(client):
    response = client.post("/api/v1/health")

    assert response.status_code == 405


def test_swagger_documentation(client):
    response = client.get("/docs")

    assert response.status_code == 200


def test_redoc_documentation(client):
    response = client.get("/redoc")

    assert response.status_code == 200


def test_openapi_schema(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/health/database" in response.json()["paths"]
