from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Department, EquipmentCategory, Vendor, Equipment, ServiceContract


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
def vendor(db_session):
    record = Vendor(name=f"Test Vendor {uuid4().hex[:12]}")
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def equipment(db_session):
    identifier = uuid4().hex[:12]

    category = EquipmentCategory(name=f"Test Category {identifier}")
    department = Department(name=f"Test Department {identifier}", code=f"TD{identifier}")

    db_session.add_all([category, department])
    db_session.flush()

    record = Equipment(equipment_code=f"EQ-{identifier}", name="Test Equipment", category_id=category.id, department_id=department.id, criticality="high")

    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def contract(db_session, equipment, vendor):
    record = ServiceContract(contract_code=f"SC-{uuid4().hex[:12]}", equipment_id=equipment.id, vendor_id=vendor.id, contract_type="amc", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), contract_cost=Decimal("25000.50"), coverage_details="Preventive maintenance")

    db_session.add(record)
    db_session.flush()
    return record


def test_contract_creation(contract):
    assert isinstance(contract.id, UUID)
    assert contract.contract_type == "amc"
    assert contract.created_at is not None
    assert contract.updated_at is not None


@pytest.mark.parametrize("contract_type", ["warranty", "amc", "cmc"])
def test_valid_contract_type(db_session, contract, contract_type):
    contract.contract_type = contract_type
    db_session.flush()
    db_session.refresh(contract)

    assert contract.contract_type == contract_type


def test_equipment_relationship(contract, equipment):
    assert contract.equipment_id == equipment.id
    assert contract.equipment.name == equipment.name


def test_vendor_relationship(contract, vendor):
    assert contract.vendor_id == vendor.id
    assert contract.vendor is not None
    assert contract.vendor.name == vendor.name


def test_contract_without_vendor(db_session, contract):
    contract.vendor_id = None
    db_session.flush()
    db_session.refresh(contract)

    assert contract.vendor_id is None
    assert contract.vendor is None


def test_contract_without_cost(db_session, contract):
    contract.contract_cost = None
    db_session.flush()
    db_session.refresh(contract)

    assert contract.contract_cost is None


def test_multiple_equipment_contracts(db_session, contract, equipment):
    record = ServiceContract(contract_code=f"SC-{uuid4().hex[:12]}", equipment_id=equipment.id, contract_type="warranty", start_date=date(2025, 1, 1), end_date=date(2025, 12, 31))

    db_session.add(record)
    db_session.flush()

    count = db_session.scalar(select(func.count()).select_from(ServiceContract).where(ServiceContract.equipment_id == equipment.id))

    assert count == 2


def test_duplicate_contract_code(db_session, contract, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(ServiceContract(contract_code=contract.contract_code, equipment_id=equipment.id, contract_type="cmc", start_date=date(2027, 1, 1), end_date=date(2027, 12, 31)))
            db_session.flush()


def test_invalid_contract_type(db_session, contract):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            contract.contract_type = "invalid"
            db_session.flush()


def test_invalid_contract_dates(db_session, contract):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            contract.end_date = date(2025, 12, 31)
            db_session.flush()


def test_same_day_contract(db_session, contract):
    contract.end_date = contract.start_date
    db_session.flush()
    db_session.refresh(contract)

    assert contract.end_date == contract.start_date
    assert contract.get_status(contract.start_date) == "active"


def test_negative_contract_cost(db_session, contract):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            contract.contract_cost = Decimal("-100.00")
            db_session.flush()


def test_zero_contract_cost(db_session, contract):
    contract.contract_cost = Decimal("0.00")
    db_session.flush()
    db_session.refresh(contract)

    assert contract.contract_cost == Decimal("0.00")


def test_contract_cost_precision(db_session, contract):
    db_session.refresh(contract)

    assert isinstance(contract.contract_cost, Decimal)
    assert contract.contract_cost == Decimal("25000.50")


@pytest.mark.parametrize(
    "as_of, expected",
    [
        (date(2025, 12, 31), "upcoming"),
        (date(2026, 1, 1), "active"),
        (date(2026, 6, 15), "active"),
        (date(2026, 12, 31), "active"),
        (date(2027, 1, 1), "expired")
    ]
)
def test_contract_status(contract, as_of, expected):
    assert contract.get_status(as_of) == expected


def test_cancelled_contract(db_session, contract):
    contract.cancelled_at = datetime(2026, 6, 1, tzinfo=timezone.utc)
    contract.cancellation_reason = "Contract terminated"

    db_session.flush()
    db_session.refresh(contract)

    assert contract.get_status(date(2026, 6, 15)) == "cancelled"
    assert contract.cancellation_reason == "Contract terminated"


def test_cancellation_without_reason(db_session, contract):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            contract.cancelled_at = datetime(2026, 6, 1, tzinfo=timezone.utc)
            contract.cancellation_reason = None
            db_session.flush()


@pytest.mark.parametrize("field", ["equipment_id", "vendor_id"])
def test_invalid_contract_foreign_key(db_session, contract, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(contract, field, uuid4())
            db_session.flush()


def test_equipment_deletion_restricted(db_session, contract, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(equipment)
            db_session.flush()


def test_vendor_deletion_restricted(db_session, contract, vendor):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(vendor)
            db_session.flush()


def test_contract_update(db_session, contract):
    contract.coverage_details = "Preventive and corrective maintenance"
    contract.exclusions = "Consumable parts"
    contract.contract_cost = Decimal("30000.00")

    db_session.flush()
    db_session.refresh(contract)

    assert contract.coverage_details == "Preventive and corrective maintenance"
    assert contract.exclusions == "Consumable parts"
    assert contract.contract_cost == Decimal("30000.00")


def test_contract_deletion(db_session, contract):
    contract_id = contract.id

    db_session.delete(contract)
    db_session.flush()

    assert db_session.get(ServiceContract, contract_id) is None


def test_contract_timezone_aware_timestamps(contract):
    assert contract.created_at.utcoffset() is not None
    assert contract.updated_at.utcoffset() is not None


def test_contract_transaction_rollback(db_session, equipment):
    code = f"SC-{uuid4().hex[:12]}"

    transaction = db_session.begin_nested()

    db_session.add(ServiceContract(contract_code=code, equipment_id=equipment.id, contract_type="amc", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31)))

    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(ServiceContract).where(ServiceContract.contract_code == code)) == 1

    transaction.rollback()

    assert db_session.scalar(select(func.count()).select_from(ServiceContract).where(ServiceContract.contract_code == code)) == 0
