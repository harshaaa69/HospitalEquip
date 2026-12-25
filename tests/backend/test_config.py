from backend.app.core.config import settings, get_settings


def test_application_name():
    assert settings.app_name == "HospitalEquip"


def test_backend_port():
    assert settings.app_port == 8000


def test_frontend_url():
    assert settings.frontend_url == "http://localhost:3000"


def test_database_configuration():
    assert settings.db_name == "hospital_equip_db"
    assert settings.db_test_name == "hospital_equip_test_db"
    assert settings.db_name != settings.db_test_name


def test_database_driver():
    assert settings.get_database_url().drivername == "postgresql+psycopg"


def test_development_database_url():
    assert settings.get_database_url().database == settings.db_name


def test_testing_database_url():
    assert settings.get_database_url(testing=True).database == settings.db_test_name


def test_database_password():
    assert settings.db_password.get_secret_value()
    assert settings.db_password.get_secret_value() != "replace_with_database_password"


def test_jwt_configuration():
    assert len(settings.jwt_secret_key.get_secret_value()) >= 64
    assert settings.jwt_algorithm == "HS256"


def test_settings_cache():
    assert get_settings() is settings
