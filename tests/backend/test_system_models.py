from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Role, User, Notification, AuditLog, RefreshToken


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
def user(db_session):
    role = Role(name="administrator")

    db_session.add(role)
    db_session.flush()

    record = User(role_id=role.id, full_name="Test Administrator", email=f"{uuid4().hex}@example.com", password_hash="test-password-hash")

    db_session.add(record)
    db_session.flush()

    return record


@pytest.fixture
def notification(db_session, user):
    record = Notification(user_id=user.id, notification_type="maintenance_due", title="Maintenance Reminder", message="Preventive maintenance is due")

    db_session.add(record)
    db_session.flush()

    return record


@pytest.fixture
def audit_log(db_session, user):
    record = AuditLog(user_id=user.id, action="update", entity_type="equipment", entity_id=uuid4(), description="Equipment details updated", previous_values={"status": "operational"}, new_values={"status": "under_maintenance"})

    db_session.add(record)
    db_session.flush()

    return record


@pytest.fixture
def refresh_token(db_session, user):
    now = datetime.now(timezone.utc)

    record = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), created_at=now, expires_at=now + timedelta(days=30))

    db_session.add(record)
    db_session.flush()

    return record


def test_notification_creation(notification):
    assert isinstance(notification.id, UUID)
    assert notification.notification_type == "maintenance_due"
    assert notification.title == "Maintenance Reminder"
    assert notification.priority == "medium"
    assert notification.is_read is False
    assert notification.read_at is None


def test_notification_user_relationship(notification, user):
    assert notification.user.id == user.id


@pytest.mark.parametrize("notification_type", [
    "maintenance_due",
    "maintenance_overdue",
    "service_request",
    "technician_assignment",
    "service_update",
    "contract_expiry",
    "risk_alert",
    "system"
])
def test_valid_notification_types(db_session, notification, notification_type):
    notification.notification_type = notification_type

    db_session.flush()

    assert notification.notification_type == notification_type


@pytest.mark.parametrize("priority", ["low", "medium", "high", "critical"])
def test_valid_notification_priorities(db_session, notification, priority):
    notification.priority = priority

    db_session.flush()

    assert notification.priority == priority


@pytest.mark.parametrize("field,value", [
    ("notification_type", "invalid"),
    ("priority", "urgent"),
    ("title", ""),
    ("title", "   "),
    ("message", ""),
    ("message", "   ")
])
def test_invalid_notification_values(db_session, notification, field, value):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(notification, field, value)
            db_session.flush()


def test_notification_mark_as_read(db_session, notification):
    notification.is_read = True
    notification.read_at = notification.created_at + timedelta(minutes=1)

    db_session.flush()
    db_session.refresh(notification)

    assert notification.is_read is True
    assert notification.read_at is not None


def test_notification_mark_as_unread(db_session, notification):
    notification.is_read = True
    notification.read_at = notification.created_at + timedelta(minutes=1)

    db_session.flush()

    notification.is_read = False
    notification.read_at = None

    db_session.flush()

    assert notification.is_read is False
    assert notification.read_at is None


def test_read_notification_requires_timestamp(db_session, notification):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            notification.is_read = True
            db_session.flush()


def test_unread_notification_rejects_timestamp(db_session, notification):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            notification.read_at = notification.created_at
            db_session.flush()


def test_notification_invalid_read_date(db_session, notification):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            notification.is_read = True
            notification.read_at = notification.created_at - timedelta(seconds=1)

            db_session.flush()


def test_notification_optional_reference(notification):
    assert notification.reference_type is None
    assert notification.reference_id is None


def test_notification_complete_reference(db_session, notification):
    identifier = uuid4()

    notification.reference_type = "equipment"
    notification.reference_id = identifier

    db_session.flush()
    db_session.refresh(notification)

    assert notification.reference_type == "equipment"
    assert notification.reference_id == identifier


@pytest.mark.parametrize("field,value", [
    ("reference_type", "equipment"),
    ("reference_id", uuid4())
])
def test_notification_incomplete_reference(db_session, notification, field, value):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(notification, field, value)
            db_session.flush()


def test_notification_invalid_user(db_session, notification):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            notification.user_id = uuid4()
            db_session.flush()


def test_notification_user_deletion_restricted(db_session, notification, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(user)
            db_session.flush()


def test_notification_timezone_awareness(notification):
    assert notification.created_at.utcoffset() is not None


def test_notification_unread_query(db_session, notification, user):
    record = Notification(user_id=user.id, notification_type="system", title="System Update", message="Test notification")

    db_session.add(record)
    db_session.flush()

    record.is_read = True
    record.read_at = record.created_at

    db_session.flush()

    unread = db_session.scalars(select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))).all()

    assert len(unread) == 1
    assert unread[0].id == notification.id


def test_notification_transaction_rollback(db_session, user):
    transaction = db_session.begin_nested()

    record = Notification(user_id=user.id, notification_type="system", title="Rollback Test", message="Temporary notification")

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    transaction.rollback()

    assert db_session.get(Notification, identifier) is None


def test_audit_log_creation(audit_log):
    assert isinstance(audit_log.id, UUID)
    assert audit_log.action == "update"
    assert audit_log.entity_type == "equipment"
    assert audit_log.outcome == "success"


def test_audit_log_user_relationship(audit_log, user):
    actor = audit_log.user

    assert actor is not None
    assert actor.id == user.id


@pytest.mark.parametrize("action", [
    "create",
    "update",
    "delete",
    "login",
    "logout",
    "login_failed",
    "assign",
    "status_change",
    "approve",
    "reject",
    "export",
    "token_refresh",
    "token_revoke"
])
def test_valid_audit_actions(db_session, audit_log, action):
    audit_log.action = action

    db_session.flush()

    assert audit_log.action == action


@pytest.mark.parametrize("outcome", ["success", "failure"])
def test_valid_audit_outcomes(db_session, audit_log, outcome):
    audit_log.outcome = outcome

    db_session.flush()

    assert audit_log.outcome == outcome


@pytest.mark.parametrize("field,value", [
    ("action", "invalid"),
    ("outcome", "pending"),
    ("entity_type", ""),
    ("entity_type", "   "),
    ("description", ""),
    ("description", "   ")
])
def test_invalid_audit_values(db_session, audit_log, field, value):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(audit_log, field, value)
            db_session.flush()


def test_audit_jsonb_persistence(db_session, audit_log):
    previous = {
        "status": "operational",
        "details": {"active": True, "count": 2},
        "tags": ["equipment", "maintenance"]
    }

    updated = {
        "status": "under_maintenance",
        "details": {"active": False, "count": 3},
        "tags": ["equipment", "service"]
    }

    audit_log.previous_values = previous
    audit_log.new_values = updated

    db_session.flush()
    db_session.refresh(audit_log)

    assert audit_log.previous_values == previous
    assert audit_log.new_values == updated


def test_audit_jsonb_query(db_session, audit_log):
    records = db_session.scalars(select(AuditLog).where(AuditLog.new_values["status"].as_string() == "under_maintenance")).all()

    assert len(records) == 1
    assert records[0].id == audit_log.id


def test_audit_optional_jsonb(db_session, audit_log):
    audit_log.previous_values = None
    audit_log.new_values = None

    db_session.flush()
    db_session.refresh(audit_log)

    assert audit_log.previous_values is None
    assert audit_log.new_values is None


def test_audit_system_event_without_user(db_session):
    record = AuditLog(action="create", entity_type="system", description="Scheduled system operation")

    db_session.add(record)
    db_session.flush()

    assert record.user_id is None
    assert record.user is None


def test_audit_failed_login_without_user(db_session):
    record = AuditLog(action="login_failed", entity_type="authentication", description="Invalid login credentials", outcome="failure")

    db_session.add(record)
    db_session.flush()

    assert record.user_id is None
    assert record.outcome == "failure"


def test_audit_optional_metadata(db_session, audit_log):
    audit_log.ip_address = "127.0.0.1"
    audit_log.user_agent = "HospitalEquip Test Client"

    db_session.flush()
    db_session.refresh(audit_log)

    assert audit_log.ip_address == "127.0.0.1"
    assert audit_log.user_agent == "HospitalEquip Test Client"


def test_audit_invalid_user(db_session, audit_log):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            audit_log.user_id = uuid4()
            db_session.flush()


def test_audit_user_deletion_restricted(db_session, audit_log, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(user)
            db_session.flush()


def test_audit_timezone_awareness(audit_log):
    assert audit_log.created_at.utcoffset() is not None


def test_audit_transaction_rollback(db_session, user):
    transaction = db_session.begin_nested()

    record = AuditLog(user_id=user.id, action="create", entity_type="system", description="Rollback verification")

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    transaction.rollback()

    assert db_session.get(AuditLog, identifier) is None


def test_refresh_token_creation(refresh_token):
    assert isinstance(refresh_token.id, UUID)
    assert isinstance(refresh_token.family_id, UUID)
    assert len(refresh_token.token_hash) == 64
    assert refresh_token.parent_token_id is None
    assert refresh_token.revoked_at is None
    assert refresh_token.revocation_reason is None
    assert refresh_token.last_used_at is None


def test_refresh_token_user_relationship(refresh_token, user):
    assert refresh_token.user.id == user.id


def test_refresh_token_hashing():
    raw_token = token_urlsafe(64)
    result = RefreshToken.hash_token(raw_token)

    assert result == sha256(raw_token.encode("utf-8")).hexdigest()
    assert result != raw_token
    assert len(result) == 64


def test_refresh_token_hash_determinism():
    raw_token = token_urlsafe(64)

    assert RefreshToken.hash_token(raw_token) == RefreshToken.hash_token(raw_token)


def test_refresh_token_distinct_hashes():
    assert RefreshToken.hash_token(token_urlsafe(64)) != RefreshToken.hash_token(token_urlsafe(64))


def test_refresh_token_empty_value():
    with pytest.raises(ValueError):
        RefreshToken.hash_token("")


def test_refresh_token_active(refresh_token):
    assert refresh_token.is_active(refresh_token.created_at)
    assert not refresh_token.is_expired(refresh_token.created_at)


def test_refresh_token_before_creation(refresh_token):
    assert not refresh_token.is_active(refresh_token.created_at - timedelta(seconds=1))


def test_refresh_token_before_expiry(refresh_token):
    assert refresh_token.is_active(refresh_token.expires_at - timedelta(microseconds=1))


def test_refresh_token_exact_expiry(refresh_token):
    assert refresh_token.is_expired(refresh_token.expires_at)
    assert not refresh_token.is_active(refresh_token.expires_at)


def test_refresh_token_after_expiry(refresh_token):
    timestamp = refresh_token.expires_at + timedelta(seconds=1)

    assert refresh_token.is_expired(timestamp)
    assert not refresh_token.is_active(timestamp)


@pytest.mark.parametrize("invalid_hash", [
    "",
    "abc",
    "a" * 63,
    "A" * 64,
    "g" * 64
])
def test_invalid_token_hash(db_session, refresh_token, invalid_hash):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.token_hash = invalid_hash
            db_session.flush()


def test_duplicate_token_hash(db_session, refresh_token, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            record = RefreshToken(user_id=user.id, token_hash=refresh_token.token_hash, created_at=refresh_token.created_at, expires_at=refresh_token.expires_at)

            db_session.add(record)
            db_session.flush()


@pytest.mark.parametrize("offset", [0, -1])
def test_invalid_token_expiry(db_session, refresh_token, offset):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.expires_at = refresh_token.created_at + timedelta(seconds=offset)
            db_session.flush()


def test_token_revocation(db_session, refresh_token):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    refresh_token.revoked_at = timestamp
    refresh_token.revocation_reason = "logout"

    db_session.flush()
    db_session.refresh(refresh_token)

    assert not refresh_token.is_active(timestamp)
    assert refresh_token.revocation_reason == "logout"


def test_token_revocation_without_reason(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.revoked_at = refresh_token.created_at
            db_session.flush()


@pytest.mark.parametrize("reason", ["", "   "])
def test_token_blank_revocation_reason(db_session, refresh_token, reason):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.revoked_at = refresh_token.created_at
            refresh_token.revocation_reason = reason

            db_session.flush()


def test_token_reason_without_revocation(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.revocation_reason = "logout"
            db_session.flush()


def test_token_revocation_before_creation(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.revoked_at = refresh_token.created_at - timedelta(seconds=1)
            refresh_token.revocation_reason = "logout"

            db_session.flush()


def test_token_valid_last_used_timestamp(db_session, refresh_token):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    refresh_token.last_used_at = timestamp

    db_session.flush()
    db_session.refresh(refresh_token)

    assert refresh_token.last_used_at == timestamp


@pytest.mark.parametrize("boundary", ["before_creation", "at_expiry", "after_expiry"])
def test_token_invalid_last_used_timestamp(db_session, refresh_token, boundary):
    timestamps = {
        "before_creation": refresh_token.created_at - timedelta(seconds=1),
        "at_expiry": refresh_token.expires_at,
        "after_expiry": refresh_token.expires_at + timedelta(seconds=1)
    }

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.last_used_at = timestamps[boundary]
            db_session.flush()


def test_token_invalid_user(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.user_id = uuid4()
            db_session.flush()


def test_token_invalid_parent(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.parent_token_id = uuid4()
            db_session.flush()


def test_token_self_reference_rejected(db_session, refresh_token):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            refresh_token.parent_token_id = refresh_token.id
            db_session.flush()


def test_token_rotation_relationship(db_session, refresh_token, user):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    refresh_token.revoked_at = timestamp
    refresh_token.revocation_reason = "rotated"
    refresh_token.last_used_at = timestamp

    replacement = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), family_id=refresh_token.family_id, parent_token_id=refresh_token.id, created_at=timestamp, expires_at=timestamp + timedelta(days=30))

    db_session.add(replacement)
    db_session.flush()

    parent = replacement.parent_token

    assert parent is not None
    assert parent.id == refresh_token.id
    assert replacement.family_id == refresh_token.family_id
    assert replacement.user_id == refresh_token.user_id
    assert not refresh_token.is_active(timestamp)
    assert replacement.is_active(timestamp)


def test_token_duplicate_parent_rejected(db_session, refresh_token, user):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    replacement = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), family_id=refresh_token.family_id, parent_token_id=refresh_token.id, created_at=timestamp, expires_at=timestamp + timedelta(days=30))

    db_session.add(replacement)
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            duplicate = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), family_id=refresh_token.family_id, parent_token_id=refresh_token.id, created_at=timestamp, expires_at=timestamp + timedelta(days=30))

            db_session.add(duplicate)
            db_session.flush()


def test_token_independent_sessions(db_session, refresh_token, user):
    record = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), created_at=refresh_token.created_at, expires_at=refresh_token.expires_at)

    db_session.add(record)
    db_session.flush()

    assert record.family_id != refresh_token.family_id
    assert record.parent_token_id is None
    assert refresh_token.parent_token_id is None


def test_token_family_query(db_session, refresh_token, user):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    replacement = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), family_id=refresh_token.family_id, parent_token_id=refresh_token.id, created_at=timestamp, expires_at=timestamp + timedelta(days=30))

    db_session.add(replacement)
    db_session.flush()

    records = db_session.scalars(select(RefreshToken).where(RefreshToken.family_id == refresh_token.family_id).order_by(RefreshToken.created_at)).all()

    assert len(records) == 2
    assert records[0].id == refresh_token.id
    assert records[1].id == replacement.id


def test_token_user_deletion_restricted(db_session, refresh_token, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(user)
            db_session.flush()


def test_token_parent_deletion_restricted(db_session, refresh_token, user):
    timestamp = refresh_token.created_at + timedelta(minutes=1)

    replacement = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), family_id=refresh_token.family_id, parent_token_id=refresh_token.id, created_at=timestamp, expires_at=timestamp + timedelta(days=30))

    db_session.add(replacement)
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(refresh_token)
            db_session.flush()


def test_token_optional_metadata(db_session, refresh_token):
    refresh_token.ip_address = "::1"
    refresh_token.user_agent = "HospitalEquip Test Client"

    db_session.flush()
    db_session.refresh(refresh_token)

    assert refresh_token.ip_address == "::1"
    assert refresh_token.user_agent == "HospitalEquip Test Client"


def test_token_timezone_awareness(refresh_token):
    assert refresh_token.created_at.utcoffset() is not None
    assert refresh_token.expires_at.utcoffset() is not None


def test_token_transaction_rollback(db_session, user):
    transaction = db_session.begin_nested()
    now = datetime.now(timezone.utc)

    record = RefreshToken(user_id=user.id, token_hash=RefreshToken.hash_token(token_urlsafe(64)), created_at=now, expires_at=now + timedelta(days=30))

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    transaction.rollback()

    assert db_session.get(RefreshToken, identifier) is None
