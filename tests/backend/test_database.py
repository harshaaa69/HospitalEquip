from sqlalchemy import text
from backend.app.core.config import settings


def test_database_connection(test_engine):
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_database_name(test_engine):
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT current_database()")).scalar_one() == settings.db_test_name


def test_database_user(test_engine):
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT current_user")).scalar_one() == settings.db_user


def test_database_port(test_engine):
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT inet_server_port()")).scalar_one() == settings.db_port


def test_database_role_privileges(test_engine):
    with test_engine.connect() as connection:
        result = connection.execute(text("SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls FROM pg_roles WHERE rolname = current_user")).one()

    assert tuple(result) == (False, False, False, False, False)


def test_database_encoding(test_engine):
    with test_engine.connect() as connection:
        assert connection.execute(text("SHOW server_encoding")).scalar_one() == "UTF8"
