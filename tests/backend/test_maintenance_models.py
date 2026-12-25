from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Role, Department, User, EquipmentCategory, Equipment, Vendor, ServiceRequest, MaintenanceSchedule, MaintenanceRecord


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
def vendor(db_session):
    record = Vendor(name=f"Vendor {uuid4().hex[:12]}")

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def service_request(db_session, equipment, users):
    record = ServiceRequest(request_code=f"SR-{uuid4().hex[:12]}", equipment_id=equipment.id, reported_by_id=users["hospital_staff"].id, title="Equipment malfunction", description="Equipment requires corrective maintenance")

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def schedule(db_session, equipment, users):
    record = MaintenanceSchedule(schedule_code=f"MS-{uuid4().hex[:12]}", equipment_id=equipment.id, created_by_id=users["administrator"].id, technician_id=users["maintenance_technician"].id, title="Periodic maintenance", frequency_days=30, due_date=date(2027, 1, 15))

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def maintenance_record(db_session, equipment, schedule, users, vendor):
    started_at = datetime.now(timezone.utc)

    record = MaintenanceRecord(record_code=f"MR-{uuid4().hex[:12]}", equipment_id=equipment.id, maintenance_schedule_id=schedule.id, performed_by_id=users["maintenance_technician"].id, vendor_id=vendor.id, maintenance_type="preventive", started_at=started_at, completed_at=started_at + timedelta(hours=2), downtime_started_at=started_at - timedelta(hours=1), downtime_ended_at=started_at + timedelta(hours=2), work_performed="Inspection and preventive maintenance completed", labor_cost=Decimal("1500.00"), parts_cost=Decimal("2500.50"), other_cost=Decimal("500.00"), outcome="resolved")

    db_session.add(record)
    db_session.flush()
    return record


def test_schedule_creation(schedule):
    assert isinstance(schedule.id, UUID)
    assert schedule.status == "scheduled"
    assert schedule.frequency_days == 30
    assert schedule.created_at is not None


def test_schedule_relationships(schedule, equipment, users):
    assert schedule.equipment.id == equipment.id
    assert schedule.created_by.id == users["administrator"].id

    technician = schedule.technician

    assert technician is not None
    assert technician.id == users["maintenance_technician"].id


def test_schedule_without_technician(db_session, schedule):
    schedule.technician_id = None

    db_session.flush()
    db_session.refresh(schedule)

    assert schedule.technician is None


@pytest.mark.parametrize("frequency", [None, 1, 30, 90, 365])
def test_valid_schedule_frequency(db_session, schedule, frequency):
    schedule.frequency_days = frequency

    db_session.flush()
    db_session.refresh(schedule)

    assert schedule.frequency_days == frequency


@pytest.mark.parametrize("frequency", [0, -1, -30])
def test_invalid_schedule_frequency(db_session, schedule, frequency):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            schedule.frequency_days = frequency
            db_session.flush()


def test_duplicate_schedule_code(db_session, schedule):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            record = MaintenanceSchedule(schedule_code=schedule.schedule_code, equipment_id=schedule.equipment_id, created_by_id=schedule.created_by_id, title="Duplicate schedule", due_date=schedule.due_date)

            db_session.add(record)
            db_session.flush()


@pytest.mark.parametrize("status", ["scheduled", "in_progress", "completed", "cancelled"])
def test_valid_schedule_status(db_session, schedule, status):
    schedule.status = status

    if status in {"in_progress", "completed"}:
        schedule.started_at = datetime.now(timezone.utc)

    if status == "completed":
        assert schedule.started_at is not None
        schedule.completed_at = schedule.started_at + timedelta(hours=1)

    if status == "cancelled":
        schedule.cancellation_reason = "Maintenance rescheduled"

    db_session.flush()
    db_session.refresh(schedule)

    assert schedule.status == status


def test_invalid_schedule_status(db_session, schedule):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            schedule.status = "invalid"
            db_session.flush()


@pytest.mark.parametrize("status", ["in_progress", "completed"])
def test_schedule_without_start_timestamp(db_session, schedule, status):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            schedule.status = status

            if status == "completed":
                schedule.completed_at = datetime.now(timezone.utc)

            db_session.flush()


def test_schedule_completion_without_timestamp(db_session, schedule):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            schedule.status = "completed"
            schedule.started_at = datetime.now(timezone.utc)
            db_session.flush()


def test_schedule_completion_before_start(db_session, schedule):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            started_at = datetime.now(timezone.utc)

            schedule.status = "completed"
            schedule.started_at = started_at
            schedule.completed_at = started_at - timedelta(minutes=1)

            db_session.flush()


@pytest.mark.parametrize("reason", [None, "", "   "])
def test_schedule_cancellation_without_reason(db_session, schedule, reason):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            schedule.status = "cancelled"
            schedule.cancellation_reason = reason
            db_session.flush()


@pytest.mark.parametrize("offset,expected", [(-1, False), (0, False), (1, True), (30, True)])
def test_schedule_overdue(schedule, offset, expected):
    assert schedule.is_overdue(schedule.due_date + timedelta(days=offset)) == expected


@pytest.mark.parametrize("status,expected", [("scheduled", True), ("in_progress", True), ("completed", False), ("cancelled", False)])
def test_overdue_by_status(schedule, status, expected):
    schedule.status = status

    assert schedule.is_overdue(schedule.due_date + timedelta(days=1)) == expected


@pytest.mark.parametrize("field", ["equipment_id", "created_by_id", "technician_id"])
def test_invalid_schedule_foreign_key(db_session, schedule, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(schedule, field, uuid4())
            db_session.flush()


def test_scheduled_equipment_deletion_restricted(db_session, schedule, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(equipment)
            db_session.flush()


@pytest.mark.parametrize("role_name", ["administrator", "maintenance_technician"])
def test_schedule_user_deletion_restricted(db_session, schedule, users, role_name):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(users[role_name])
            db_session.flush()


def test_preventive_record_creation(maintenance_record):
    assert isinstance(maintenance_record.id, UUID)
    assert maintenance_record.maintenance_type == "preventive"
    assert maintenance_record.maintenance_schedule_id is not None
    assert maintenance_record.service_request_id is None
    assert maintenance_record.outcome == "resolved"


def test_corrective_record_creation(db_session, equipment, service_request, users):
    started_at = datetime.now(timezone.utc)

    record = MaintenanceRecord(record_code=f"MR-{uuid4().hex[:12]}", equipment_id=equipment.id, service_request_id=service_request.id, performed_by_id=users["maintenance_technician"].id, maintenance_type="corrective", started_at=started_at, completed_at=started_at + timedelta(hours=1), work_performed="Corrective maintenance completed", outcome="resolved")

    db_session.add(record)
    db_session.flush()
    db_session.refresh(record)

    assert record.maintenance_type == "corrective"
    assert record.maintenance_schedule_id is None

    request = record.service_request

    assert request is not None
    assert request.id == service_request.id


def test_maintenance_record_relationships(maintenance_record, equipment, schedule, users, vendor):
    assert maintenance_record.equipment.id == equipment.id
    assert maintenance_record.performed_by.id == users["maintenance_technician"].id

    linked_schedule = maintenance_record.maintenance_schedule
    linked_vendor = maintenance_record.vendor

    assert linked_schedule is not None
    assert linked_schedule.id == schedule.id
    assert linked_vendor is not None
    assert linked_vendor.id == vendor.id


def test_record_without_vendor(db_session, maintenance_record):
    maintenance_record.vendor_id = None

    db_session.flush()
    db_session.refresh(maintenance_record)

    assert maintenance_record.vendor is None


def test_duplicate_record_code(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            record = MaintenanceRecord(record_code=maintenance_record.record_code, equipment_id=maintenance_record.equipment_id, maintenance_schedule_id=maintenance_record.maintenance_schedule_id, performed_by_id=maintenance_record.performed_by_id, maintenance_type="preventive", started_at=maintenance_record.started_at, completed_at=maintenance_record.completed_at, work_performed="Duplicate maintenance record", outcome="resolved")

            db_session.add(record)
            db_session.flush()


def test_invalid_maintenance_type(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.maintenance_type = "invalid"
            db_session.flush()


def test_preventive_record_without_schedule(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.maintenance_schedule_id = None
            db_session.flush()


def test_corrective_record_without_request(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.maintenance_type = "corrective"
            maintenance_record.maintenance_schedule_id = None
            db_session.flush()


@pytest.mark.parametrize("maintenance_type", ["preventive", "corrective"])
def test_record_with_multiple_sources(db_session, maintenance_record, service_request, maintenance_type):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.maintenance_type = maintenance_type
            maintenance_record.service_request_id = service_request.id
            db_session.flush()


@pytest.mark.parametrize("outcome", ["resolved", "partially_resolved", "unresolved"])
def test_valid_maintenance_outcome(db_session, maintenance_record, outcome):
    maintenance_record.outcome = outcome

    db_session.flush()
    db_session.refresh(maintenance_record)

    assert maintenance_record.outcome == outcome


def test_invalid_maintenance_outcome(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.outcome = "invalid"
            db_session.flush()


@pytest.mark.parametrize("work", ["", "   "])
def test_empty_maintenance_work(db_session, maintenance_record, work):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.work_performed = work
            db_session.flush()


def test_maintenance_completion_before_start(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.completed_at = maintenance_record.started_at - timedelta(minutes=1)
            db_session.flush()


def test_zero_maintenance_duration(db_session, maintenance_record):
    maintenance_record.completed_at = maintenance_record.started_at

    db_session.flush()

    assert maintenance_record.maintenance_duration_minutes == 0.0


@pytest.mark.parametrize("field", ["downtime_started_at", "downtime_ended_at"])
def test_incomplete_downtime_interval(db_session, maintenance_record, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(maintenance_record, field, None)
            db_session.flush()


def test_invalid_downtime_interval(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            started_at = maintenance_record.downtime_started_at

            assert started_at is not None

            maintenance_record.downtime_ended_at = started_at - timedelta(minutes=1)

            db_session.flush()


def test_unrecorded_downtime(db_session, maintenance_record):
    maintenance_record.downtime_started_at = None
    maintenance_record.downtime_ended_at = None

    db_session.flush()
    db_session.refresh(maintenance_record)

    assert maintenance_record.downtime_minutes is None


def test_zero_downtime(db_session, maintenance_record):
    maintenance_record.downtime_ended_at = maintenance_record.downtime_started_at

    db_session.flush()

    assert maintenance_record.downtime_minutes == 0.0


@pytest.mark.parametrize("field", ["labor_cost", "parts_cost", "other_cost"])
def test_negative_maintenance_cost(db_session, maintenance_record, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(maintenance_record, field, Decimal("-1.00"))
            db_session.flush()


def test_zero_maintenance_cost(db_session, maintenance_record):
    maintenance_record.labor_cost = Decimal("0.00")
    maintenance_record.parts_cost = Decimal("0.00")
    maintenance_record.other_cost = Decimal("0.00")

    db_session.flush()

    assert maintenance_record.total_cost == Decimal("0.00")


def test_default_maintenance_cost(db_session, schedule, equipment, users):
    started_at = datetime.now(timezone.utc)

    record = MaintenanceRecord(record_code=f"MR-{uuid4().hex[:12]}", equipment_id=equipment.id, maintenance_schedule_id=schedule.id, performed_by_id=users["maintenance_technician"].id, maintenance_type="preventive", started_at=started_at, completed_at=started_at + timedelta(hours=1), work_performed="Routine inspection", outcome="resolved")

    db_session.add(record)
    db_session.flush()
    db_session.refresh(record)

    assert record.labor_cost == Decimal("0.00")
    assert record.parts_cost == Decimal("0.00")
    assert record.other_cost == Decimal("0.00")
    assert record.total_cost == Decimal("0.00")


def test_maintenance_cost_precision(db_session, maintenance_record):
    maintenance_record.labor_cost = Decimal("100.10")
    maintenance_record.parts_cost = Decimal("200.20")
    maintenance_record.other_cost = Decimal("300.30")

    db_session.flush()
    db_session.refresh(maintenance_record)

    assert maintenance_record.total_cost == Decimal("600.60")


def test_total_maintenance_cost(maintenance_record):
    assert maintenance_record.total_cost == Decimal("4500.50")


def test_maintenance_duration(maintenance_record):
    assert maintenance_record.maintenance_duration_minutes == 120.0


def test_equipment_downtime(maintenance_record):
    assert maintenance_record.downtime_minutes == 180.0


@pytest.mark.parametrize("field", ["equipment_id", "maintenance_schedule_id", "performed_by_id", "vendor_id"])
def test_invalid_record_foreign_key(db_session, maintenance_record, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(maintenance_record, field, uuid4())
            db_session.flush()


def test_invalid_corrective_request_reference(db_session, maintenance_record):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            maintenance_record.maintenance_type = "corrective"
            maintenance_record.maintenance_schedule_id = None
            maintenance_record.service_request_id = uuid4()

            db_session.flush()


def test_linked_schedule_deletion_restricted(db_session, maintenance_record, schedule):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(schedule)
            db_session.flush()


def test_record_vendor_deletion_restricted(db_session, maintenance_record, vendor):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(vendor)
            db_session.flush()


def test_record_technician_deletion_restricted(db_session, maintenance_record, users):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(users["maintenance_technician"])
            db_session.flush()


def test_corrective_request_deletion_restricted(db_session, maintenance_record, service_request):
    maintenance_record.maintenance_type = "corrective"
    maintenance_record.maintenance_schedule_id = None
    maintenance_record.service_request_id = service_request.id

    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(service_request)
            db_session.flush()


def test_complete_preventive_workflow(db_session, schedule, maintenance_record):
    schedule.status = "in_progress"
    schedule.started_at = maintenance_record.started_at

    db_session.flush()

    schedule.status = "completed"
    schedule.completed_at = maintenance_record.completed_at

    db_session.flush()
    db_session.refresh(schedule)

    assert schedule.status == "completed"
    assert schedule.completed_at == maintenance_record.completed_at
    assert not schedule.is_overdue(schedule.due_date + timedelta(days=30))


def test_maintenance_timezone_aware_timestamps(schedule, maintenance_record):
    for timestamp in [schedule.created_at, schedule.updated_at, maintenance_record.started_at, maintenance_record.completed_at, maintenance_record.created_at, maintenance_record.updated_at]:
        assert timestamp.utcoffset() is not None


def test_schedule_transaction_rollback(db_session, equipment, users):
    transaction = db_session.begin_nested()

    record = MaintenanceSchedule(schedule_code=f"MS-{uuid4().hex[:12]}", equipment_id=equipment.id, created_by_id=users["administrator"].id, title="Rollback test", due_date=date(2027, 1, 15))

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    assert db_session.get(MaintenanceSchedule, identifier) is not None

    transaction.rollback()

    assert db_session.get(MaintenanceSchedule, identifier) is None


def test_record_transaction_rollback(db_session, equipment, schedule, users):
    transaction = db_session.begin_nested()
    started_at = datetime.now(timezone.utc)

    record = MaintenanceRecord(record_code=f"MR-{uuid4().hex[:12]}", equipment_id=equipment.id, maintenance_schedule_id=schedule.id, performed_by_id=users["maintenance_technician"].id, maintenance_type="preventive", started_at=started_at, completed_at=started_at + timedelta(hours=1), work_performed="Rollback test", outcome="resolved")

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    assert db_session.get(MaintenanceRecord, identifier) is not None

    transaction.rollback()

    assert db_session.get(MaintenanceRecord, identifier) is None
