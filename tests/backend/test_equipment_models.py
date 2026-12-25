from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Department, EquipmentCategory, Vendor, Equipment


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
def category(db_session):
    record = EquipmentCategory(name=f"Test Category {uuid4().hex[:12]}", description="Test equipment category")
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def vendor(db_session):
    record = Vendor(name=f"Test Vendor {uuid4().hex[:12]}", contact_person="Test Contact", email="vendor@example.com")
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
def equipment(db_session, category, vendor, department):
    record = Equipment(equipment_code=f"EQ-{uuid4().hex[:12]}", name="Test Equipment", category_id=category.id, department_id=department.id, vendor_id=vendor.id, criticality="high", purchase_cost=Decimal("125000.50"), purchase_date=date(2025, 1, 1), installation_date=date(2025, 1, 15), expected_replacement_date=date(2030, 1, 15))
    db_session.add(record)
    db_session.flush()
    return record


def test_category_creation(category):
    assert isinstance(category.id, UUID)
    assert category.is_active is True
    assert category.created_at is not None
    assert category.updated_at is not None


def test_vendor_creation(vendor):
    assert isinstance(vendor.id, UUID)
    assert vendor.is_active is True
    assert vendor.email == "vendor@example.com"


def test_equipment_creation(equipment):
    assert isinstance(equipment.id, UUID)
    assert equipment.name == "Test Equipment"
    assert equipment.status == "operational"
    assert equipment.criticality == "high"


def test_equipment_category_relationship(equipment, category):
    assert equipment.category_id == category.id
    assert equipment.category.name == category.name


def test_equipment_department_relationship(equipment, department):
    assert equipment.department_id == department.id
    assert equipment.department.code == department.code


def test_equipment_vendor_relationship(equipment, vendor):
    assert equipment.vendor_id == vendor.id
    assert equipment.vendor is not None
    assert equipment.vendor.name == vendor.name


def test_equipment_without_vendor(db_session, category, department):
    record = Equipment(equipment_code=f"EQ-{uuid4().hex[:12]}", name="Equipment Without Vendor", category_id=category.id, department_id=department.id, criticality="medium")
    db_session.add(record)
    db_session.flush()

    assert record.vendor_id is None
    assert record.vendor is None


def test_duplicate_category_name(db_session, category):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(EquipmentCategory(name=category.name))
            db_session.flush()


def test_duplicate_equipment_code(db_session, equipment, category, department):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Equipment(equipment_code=equipment.equipment_code, name="Duplicate Equipment", category_id=category.id, department_id=department.id, criticality="low"))
            db_session.flush()


@pytest.mark.parametrize("status", ["operational", "under_maintenance", "out_of_service", "decommissioned"])
def test_valid_equipment_status(db_session, equipment, status):
    equipment.status = status
    db_session.flush()
    db_session.refresh(equipment)

    assert equipment.status == status


@pytest.mark.parametrize("criticality", ["low", "medium", "high", "critical"])
def test_valid_equipment_criticality(db_session, equipment, criticality):
    equipment.criticality = criticality
    db_session.flush()
    db_session.refresh(equipment)

    assert equipment.criticality == criticality


def test_invalid_equipment_status(db_session, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            equipment.status = "invalid_status"
            db_session.flush()


def test_invalid_equipment_criticality(db_session, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            equipment.criticality = "invalid_criticality"
            db_session.flush()


def test_negative_purchase_cost(db_session, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            equipment.purchase_cost = Decimal("-100.00")
            db_session.flush()


def test_zero_purchase_cost(db_session, equipment):
    equipment.purchase_cost = Decimal("0.00")
    db_session.flush()
    db_session.refresh(equipment)

    assert equipment.purchase_cost == Decimal("0.00")


def test_purchase_cost_precision(db_session, equipment):
    db_session.refresh(equipment)

    assert isinstance(equipment.purchase_cost, Decimal)
    assert equipment.purchase_cost == Decimal("125000.50")


def test_invalid_installation_date(db_session, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            equipment.installation_date = date(2024, 12, 31)
            db_session.flush()


def test_invalid_replacement_date(db_session, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            equipment.expected_replacement_date = date(2025, 1, 10)
            db_session.flush()


@pytest.mark.parametrize("field", ["category_id", "department_id", "vendor_id"])
def test_invalid_foreign_key(db_session, equipment, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(equipment, field, uuid4())
            db_session.flush()


def test_category_deletion_restricted(db_session, equipment, category):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(category)
            db_session.flush()


def test_vendor_deletion_restricted(db_session, equipment, vendor):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(vendor)
            db_session.flush()


def test_department_deletion_restricted(db_session, equipment, department):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(department)
            db_session.flush()


def test_equipment_update(db_session, equipment):
    equipment.name = "Updated Equipment"
    equipment.status = "under_maintenance"
    equipment.location = "Maintenance Room"
    db_session.flush()
    db_session.refresh(equipment)

    assert equipment.name == "Updated Equipment"
    assert equipment.status == "under_maintenance"
    assert equipment.location == "Maintenance Room"


def test_equipment_deletion(db_session, equipment):
    equipment_id = equipment.id
    db_session.delete(equipment)
    db_session.flush()

    assert db_session.get(Equipment, equipment_id) is None


def test_timezone_aware_timestamps(equipment, category, vendor):
    for record in [equipment, category, vendor]:
        assert record.created_at.utcoffset() is not None
        assert record.updated_at.utcoffset() is not None


def test_equipment_transaction_rollback(db_session, category, department):
    code = f"EQ-{uuid4().hex[:12]}"

    transaction = db_session.begin_nested()
    db_session.add(Equipment(equipment_code=code, name="Rollback Equipment", category_id=category.id, department_id=department.id, criticality="low"))
    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(Equipment).where(Equipment.equipment_code == code)) == 1

    transaction.rollback()

    assert db_session.scalar(select(func.count()).select_from(Equipment).where(Equipment.equipment_code == code)) == 0
