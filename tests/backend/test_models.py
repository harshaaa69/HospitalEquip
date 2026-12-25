from uuid import UUID, uuid4
import pytest
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Role, Department, User


@pytest.fixture
def db_session(test_engine):
    with test_engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)

        try:
            yield session
        finally:
            session.close()

            if transaction.is_active:
                transaction.rollback()


@pytest.fixture
def role(db_session):
    record = Role(name=f"test_role_{uuid4().hex[:12]}")
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def department(db_session):
    identifier = uuid4().hex[:12]
    record = Department(name=f"Test Department {identifier}", code=f"TD{identifier}")
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def user(db_session, role, department):
    record = User(role_id=role.id, department_id=department.id, full_name="Test User", email=f"{uuid4().hex}@example.com", password_hash="test_placeholder")
    db_session.add(record)
    db_session.flush()
    return record


def test_role_creation(role):
    assert isinstance(role.id, UUID)
    assert role.name.startswith("test_role_")
    assert role.created_at is not None


def test_department_creation(department):
    assert isinstance(department.id, UUID)
    assert department.is_active is True
    assert department.created_at is not None
    assert department.updated_at is not None


def test_user_creation(user):
    assert isinstance(user.id, UUID)
    assert user.full_name == "Test User"
    assert user.is_active is True
    assert user.last_login_at is None


def test_user_role_relationship(user, role):
    assert user.role_id == role.id
    assert user.role.name == role.name


def test_user_department_relationship(user, department):
    assert user.department_id == department.id
    assert user.department.code == department.code


def test_user_without_department(db_session, role):
    record = User(role_id=role.id, full_name="Test Administrator", email=f"{uuid4().hex}@example.com", password_hash="test_placeholder")
    db_session.add(record)
    db_session.flush()

    assert record.department_id is None
    assert record.department is None


def test_duplicate_role_name(db_session, role):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Role(name=role.name))
            db_session.flush()


def test_duplicate_department_name(db_session, department):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Department(name=department.name, code=uuid4().hex[:12]))
            db_session.flush()


def test_duplicate_department_code(db_session, department):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Department(name=uuid4().hex, code=department.code))
            db_session.flush()


def test_duplicate_user_email(db_session, user, role):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(User(role_id=role.id, full_name="Duplicate User", email=user.email, password_hash="test_placeholder"))
            db_session.flush()


def test_invalid_role_reference(db_session):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(User(role_id=uuid4(), full_name="Invalid Role User", email=f"{uuid4().hex}@example.com", password_hash="test_placeholder"))
            db_session.flush()


def test_invalid_department_reference(db_session, role):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(User(role_id=role.id, department_id=uuid4(), full_name="Invalid Department User", email=f"{uuid4().hex}@example.com", password_hash="test_placeholder"))
            db_session.flush()


def test_role_deletion_restricted(db_session, user, role):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(role)
            db_session.flush()


def test_department_deletion_restricted(db_session, user, department):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(department)
            db_session.flush()


def test_user_update(db_session, user):
    user.full_name = "Updated Test User"
    user.is_active = False
    db_session.flush()
    db_session.refresh(user)

    assert user.full_name == "Updated Test User"
    assert user.is_active is False


def test_user_deletion(db_session, user):
    user_id = user.id
    db_session.delete(user)
    db_session.flush()

    assert db_session.get(User, user_id) is None


def test_timezone_aware_timestamps(user):
    assert user.created_at.utcoffset() is not None
    assert user.updated_at.utcoffset() is not None


def test_transaction_rollback(db_session):
    name = f"rollback_{uuid4().hex[:12]}"

    transaction = db_session.begin_nested()
    db_session.add(Role(name=name))
    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(Role).where(Role.name == name)) == 1

    transaction.rollback()

    assert db_session.scalar(select(func.count()).select_from(Role).where(Role.name == name)) == 0


def test_case_insensitive_duplicate_email(db_session, user, role):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(User(role_id=role.id, full_name="Duplicate Email User", email=user.email.upper(), password_hash="test_placeholder"))
            db_session.flush()
