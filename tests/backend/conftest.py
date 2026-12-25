import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from backend.app.core.config import settings
from backend.app.main import app
from backend.app.api.v1.endpoints import health


@pytest.fixture(scope="session")
def test_engine():
    assert settings.db_test_name != settings.db_name
    assert settings.db_test_name == "hospital_equip_test_db"

    engine = create_engine(settings.get_database_url(testing=True), pool_pre_ping=True, connect_args={"connect_timeout": 5})

    yield engine

    engine.dispose()


@pytest.fixture
def client(test_engine, monkeypatch):
    monkeypatch.setattr(health, "engine", test_engine)

    with TestClient(app) as test_client:
        yield test_client
