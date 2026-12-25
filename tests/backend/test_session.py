from unittest.mock import patch
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker
from backend.app.db import session as database_session


@pytest.fixture
def test_session_factory(test_engine):
    return sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


def test_database_dependency_returns_session(test_session_factory):
    with patch.object(database_session, "SessionLocal", test_session_factory):
        dependency = database_session.get_db()

        try:
            session = next(dependency)

            assert isinstance(session, Session)
            assert session.autoflush is False
            assert session.expire_on_commit is False

        finally:
            dependency.close()


def test_database_dependency_uses_testing_database(test_session_factory):
    with patch.object(database_session, "SessionLocal", test_session_factory):
        dependency = database_session.get_db()

        try:
            session = next(dependency)

            database = session.execute(text("SELECT current_database()")).scalar_one()

            assert database == "hospital_equip_test_db"

        finally:
            dependency.close()


def test_database_dependency_closes_session(test_session_factory):
    session = test_session_factory()

    with patch.object(database_session, "SessionLocal", return_value=session):
        with patch.object(session, "close", wraps=session.close) as close:
            dependency = database_session.get_db()

            assert next(dependency) is session

            with pytest.raises(StopIteration):
                next(dependency)

            close.assert_called_once()


def test_database_dependency_closes_session_on_error(test_session_factory):
    session = test_session_factory()

    with patch.object(database_session, "SessionLocal", return_value=session):
        with patch.object(session, "close", wraps=session.close) as close:
            dependency = database_session.get_db()

            assert next(dependency) is session

            with pytest.raises(RuntimeError, match="Simulated request failure"):
                dependency.throw(RuntimeError("Simulated request failure"))

            close.assert_called_once()


def test_database_dependency_releases_transaction(test_session_factory):
    with patch.object(database_session, "SessionLocal", test_session_factory):
        dependency = database_session.get_db()

        try:
            session = next(dependency)

            session.execute(text("SELECT 1"))

            assert session.in_transaction()

        finally:
            dependency.close()

        assert not session.in_transaction()
