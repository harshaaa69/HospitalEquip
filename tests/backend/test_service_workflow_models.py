from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import pytest
from psycopg.errors import UniqueViolation
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Role, Department, User, EquipmentCategory, Equipment, ServiceRequest, ServiceAssignment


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
def department(db_session):
    identifier = uuid4().hex[:12]
    record = Department(name=f"Department {identifier}", code=f"DP{identifier}")
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def users(db_session, department):
    records = {}

    for name in ["administrator", "hospital_staff", "maintenance_technician"]:
        role = Role(name=name)
        db_session.add(role)
        db_session.flush()

        user = User(role_id=role.id, department_id=department.id, full_name=name.replace("_", " ").title(), email=f"{uuid4().hex}@example.com", password_hash="test-password-hash")

        db_session.add(user)
        db_session.flush()

        records[name] = user

    return records


@pytest.fixture
def equipment(db_session, department):
    identifier = uuid4().hex[:12]

    category = EquipmentCategory(name=f"Category {identifier}")
    db_session.add(category)
    db_session.flush()

    record = Equipment(equipment_code=f"EQ-{identifier}", name="Test Equipment", category_id=category.id, department_id=department.id, criticality="high")

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def service_request(db_session, equipment, users):
    record = ServiceRequest(request_code=f"SR-{uuid4().hex[:12]}", equipment_id=equipment.id, reported_by_id=users["hospital_staff"].id, title="Equipment malfunction", description="Equipment requires maintenance inspection")

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def assignment(db_session, service_request, users):
    record = ServiceAssignment(service_request_id=service_request.id, technician_id=users["maintenance_technician"].id, assigned_by_id=users["administrator"].id)

    db_session.add(record)
    db_session.flush()
    return record


def test_service_request_creation(service_request):
    assert isinstance(service_request.id, UUID)
    assert service_request.status == "open"
    assert service_request.priority == "medium"
    assert service_request.reported_at is not None


def test_request_equipment_relationship(service_request, equipment):
    assert service_request.equipment_id == equipment.id
    assert service_request.equipment.name == equipment.name


def test_request_reporter_relationship(service_request, users):
    assert service_request.reported_by.id == users["hospital_staff"].id


def test_duplicate_request_code(db_session, service_request):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            record = ServiceRequest(request_code=service_request.request_code, equipment_id=service_request.equipment_id, reported_by_id=service_request.reported_by_id, title="Duplicate request", description="Duplicate request test")
            db_session.add(record)
            db_session.flush()


@pytest.mark.parametrize("priority", ["low", "medium", "high", "critical"])
def test_valid_request_priority(db_session, service_request, priority):
    service_request.priority = priority
    db_session.flush()
    db_session.refresh(service_request)

    assert service_request.priority == priority


@pytest.mark.parametrize("status", ["open", "assigned", "in_progress", "on_hold", "resolved", "closed", "cancelled"])
def test_valid_request_status(db_session, service_request, users, status):
    service_request.status = status

    if status in {"resolved", "closed"}:
        service_request.resolved_at = service_request.reported_at + timedelta(hours=1)
        service_request.resolution_summary = "Maintenance completed"

    if status == "closed":
        service_request.closed_at = service_request.resolved_at + timedelta(minutes=30)
        service_request.closed_by_id = users["administrator"].id

    if status == "cancelled":
        service_request.cancellation_reason = "Duplicate complaint"

    db_session.flush()
    db_session.refresh(service_request)

    assert service_request.status == status


@pytest.mark.parametrize("field", ["status", "priority"])
def test_invalid_request_values(db_session, service_request, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(service_request, field, "invalid")
            db_session.flush()


def test_resolution_without_timestamp(db_session, service_request):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.status = "resolved"
            service_request.resolution_summary = "Maintenance completed"
            db_session.flush()


@pytest.mark.parametrize("summary", [None, "", "   "])
def test_resolution_without_valid_summary(db_session, service_request, summary):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.status = "resolved"
            service_request.resolved_at = service_request.reported_at + timedelta(hours=1)
            service_request.resolution_summary = summary
            db_session.flush()


def test_resolution_before_reporting(db_session, service_request):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.resolved_at = service_request.reported_at - timedelta(minutes=1)
            db_session.flush()


def test_request_closure(db_session, service_request, users):
    service_request.status = "closed"
    service_request.resolved_at = service_request.reported_at + timedelta(hours=1)
    service_request.resolution_summary = "Equipment repaired"
    service_request.closed_at = service_request.resolved_at + timedelta(minutes=30)
    service_request.closed_by_id = users["administrator"].id

    db_session.flush()
    db_session.refresh(service_request)

    assert service_request.status == "closed"
    assert service_request.closed_by.id == users["administrator"].id
    assert service_request.closed_at >= service_request.resolved_at


@pytest.mark.parametrize("field", ["closed_at", "closed_by_id"])
def test_incomplete_request_closure(db_session, service_request, users, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.status = "closed"
            service_request.resolved_at = service_request.reported_at + timedelta(hours=1)
            service_request.resolution_summary = "Maintenance completed"
            service_request.closed_at = service_request.resolved_at + timedelta(minutes=30)
            service_request.closed_by_id = users["administrator"].id
            setattr(service_request, field, None)
            db_session.flush()


def test_closure_before_resolution(db_session, service_request, users):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.status = "closed"
            service_request.resolved_at = service_request.reported_at + timedelta(hours=2)
            service_request.resolution_summary = "Maintenance completed"
            service_request.closed_at = service_request.reported_at + timedelta(hours=1)
            service_request.closed_by_id = users["administrator"].id
            db_session.flush()


@pytest.mark.parametrize("reason", [None, "", "   "])
def test_cancellation_without_valid_reason(db_session, service_request, reason):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            service_request.status = "cancelled"
            service_request.cancellation_reason = reason
            db_session.flush()


@pytest.mark.parametrize("field", ["equipment_id", "reported_by_id", "closed_by_id"])
def test_invalid_request_foreign_key(db_session, service_request, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(service_request, field, uuid4())
            db_session.flush()


def test_request_equipment_deletion_restricted(db_session, service_request, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(equipment)
            db_session.flush()


def test_reporter_deletion_restricted(db_session, service_request, users):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(users["hospital_staff"])
            db_session.flush()


def test_assignment_creation(assignment):
    assert isinstance(assignment.id, UUID)
    assert assignment.status == "assigned"
    assert assignment.assigned_at is not None
    assert assignment.ended_at is None


def test_assignment_relationships(assignment, service_request, users):
    assert assignment.service_request.id == service_request.id
    assert assignment.technician.id == users["maintenance_technician"].id
    assert assignment.assigned_by.id == users["administrator"].id


@pytest.mark.parametrize("status", ["assigned", "accepted", "in_progress", "on_hold", "completed", "reassigned", "cancelled"])
def test_valid_assignment_status(db_session, assignment, status):
    assignment.status = status

    if status in {"accepted", "in_progress", "on_hold", "completed"}:
        assignment.accepted_at = assignment.assigned_at + timedelta(minutes=10)

    if status in {"in_progress", "on_hold", "completed"}:
        assignment.started_at = assignment.assigned_at + timedelta(minutes=20)

    if status in {"completed", "reassigned", "cancelled"}:
        assignment.ended_at = assignment.assigned_at + timedelta(hours=1)

    if status in {"reassigned", "cancelled"}:
        assignment.termination_reason = "Administrative reassignment or cancellation"

    db_session.flush()
    db_session.refresh(assignment)

    assert assignment.status == status


def test_invalid_assignment_status(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = "invalid"
            db_session.flush()


def test_acceptance_without_timestamp(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = "accepted"
            db_session.flush()


def test_acceptance_before_assignment(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.accepted_at = assignment.assigned_at - timedelta(minutes=1)
            db_session.flush()


def test_start_without_acceptance(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.started_at = assignment.assigned_at + timedelta(minutes=10)
            db_session.flush()


def test_start_without_timestamp(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = "in_progress"
            assignment.accepted_at = assignment.assigned_at + timedelta(minutes=10)
            db_session.flush()


def test_start_before_acceptance(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.accepted_at = assignment.assigned_at + timedelta(minutes=20)
            assignment.started_at = assignment.assigned_at + timedelta(minutes=10)
            db_session.flush()


def test_completion_without_end_timestamp(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = "completed"
            assignment.accepted_at = assignment.assigned_at + timedelta(minutes=10)
            assignment.started_at = assignment.assigned_at + timedelta(minutes=20)
            db_session.flush()


def test_completion_before_start(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = "completed"
            assignment.accepted_at = assignment.assigned_at + timedelta(minutes=10)
            assignment.started_at = assignment.assigned_at + timedelta(minutes=30)
            assignment.ended_at = assignment.assigned_at + timedelta(minutes=20)
            db_session.flush()


def test_active_assignment_with_end_timestamp(db_session, assignment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.ended_at = assignment.assigned_at + timedelta(hours=1)
            db_session.flush()


@pytest.mark.parametrize("status", ["reassigned", "cancelled"])
@pytest.mark.parametrize("reason", [None, "", "   "])
def test_assignment_termination_without_reason(db_session, assignment, status, reason):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assignment.status = status
            assignment.ended_at = assignment.assigned_at + timedelta(hours=1)
            assignment.termination_reason = reason
            db_session.flush()


def test_duplicate_active_assignment(db_session, assignment):
    with pytest.raises(IntegrityError) as error:
        with db_session.begin_nested():
            record = ServiceAssignment(service_request_id=assignment.service_request_id, technician_id=assignment.technician_id, assigned_by_id=assignment.assigned_by_id)
            db_session.add(record)
            db_session.flush()

    original_error = error.value.orig

    assert isinstance(original_error, UniqueViolation)
    assert original_error.diag.constraint_name == "uq_service_assignments_active_request"


def test_technician_reassignment(db_session, assignment, users):
    original_id = assignment.id

    replacement = User(role_id=users["maintenance_technician"].role_id, full_name="Replacement Technician", email=f"{uuid4().hex}@example.com", password_hash="test-password-hash")

    db_session.add(replacement)
    db_session.flush()

    assignment.status = "reassigned"
    assignment.ended_at = assignment.assigned_at + timedelta(hours=1)
    assignment.termination_reason = "Technician unavailable"

    db_session.flush()

    new_assignment = ServiceAssignment(service_request_id=assignment.service_request_id, technician_id=replacement.id, assigned_by_id=assignment.assigned_by_id, assigned_at=assignment.ended_at)

    db_session.add(new_assignment)
    db_session.flush()

    assert new_assignment.id != original_id
    assert new_assignment.technician_id != assignment.technician_id
    assert new_assignment.status == "assigned"

    total = db_session.scalar(select(func.count()).select_from(ServiceAssignment).where(ServiceAssignment.service_request_id == assignment.service_request_id))

    active = db_session.scalar(select(func.count()).select_from(ServiceAssignment).where(ServiceAssignment.service_request_id == assignment.service_request_id, ServiceAssignment.ended_at.is_(None)))

    assert total == 2
    assert active == 1
    assert db_session.get(ServiceAssignment, original_id).status == "reassigned"


@pytest.mark.parametrize("field", ["service_request_id", "technician_id", "assigned_by_id"])
def test_invalid_assignment_foreign_key(db_session, assignment, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(assignment, field, uuid4())
            db_session.flush()


def test_assigned_request_deletion_restricted(db_session, assignment, service_request):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(service_request)
            db_session.flush()


@pytest.mark.parametrize("role_name", ["maintenance_technician", "administrator"])
def test_assignment_user_deletion_restricted(db_session, assignment, users, role_name):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(users[role_name])
            db_session.flush()


def test_complete_service_workflow(db_session, service_request, assignment, users):
    service_request.status = "assigned"
    db_session.flush()

    assignment.status = "accepted"
    assignment.accepted_at = assignment.assigned_at + timedelta(minutes=10)
    db_session.flush()

    assignment.status = "in_progress"
    assignment.started_at = assignment.assigned_at + timedelta(minutes=20)
    service_request.status = "in_progress"
    db_session.flush()

    assignment.status = "on_hold"
    service_request.status = "on_hold"
    db_session.flush()

    assignment.status = "in_progress"
    service_request.status = "in_progress"
    db_session.flush()

    assignment.status = "completed"
    assignment.ended_at = max(assignment.started_at, service_request.reported_at) + timedelta(hours=2)
    assignment.work_summary = "Maintenance completed and inspected"

    service_request.status = "resolved"
    service_request.resolved_at = assignment.ended_at
    service_request.resolution_summary = assignment.work_summary

    db_session.flush()

    service_request.status = "closed"
    service_request.closed_at = service_request.resolved_at + timedelta(minutes=30)
    service_request.closed_by_id = users["administrator"].id

    db_session.flush()
    db_session.refresh(service_request)
    db_session.refresh(assignment)

    assert service_request.status == "closed"
    assert assignment.status == "completed"
    assert service_request.closed_at >= assignment.ended_at
    assert service_request.closed_by.id == users["administrator"].id


def test_workflow_timezone_aware_timestamps(service_request, assignment):
    for timestamp in [service_request.reported_at, service_request.created_at, service_request.updated_at, assignment.assigned_at, assignment.created_at, assignment.updated_at]:
        assert timestamp.utcoffset() is not None


def test_assignment_transaction_rollback(db_session, service_request, users):
    transaction = db_session.begin_nested()

    record = ServiceAssignment(service_request_id=service_request.id, technician_id=users["maintenance_technician"].id, assigned_by_id=users["administrator"].id)

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    assert db_session.get(ServiceAssignment, identifier) is not None

    transaction.rollback()

    assert db_session.get(ServiceAssignment, identifier) is None
