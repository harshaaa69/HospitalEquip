from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.models import Role, Department, User, EquipmentCategory, Equipment, EquipmentStatusHistory, RiskAssessment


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
def user(db_session, department):
    role = Role(name="administrator")

    db_session.add(role)
    db_session.flush()

    record = User(role_id=role.id, department_id=department.id, full_name="Test Administrator", email=f"{uuid4().hex}@example.com", password_hash="test-password-hash")

    db_session.add(record)
    db_session.flush()

    return record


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
def history(db_session, equipment, user):
    record = EquipmentStatusHistory(equipment_id=equipment.id, changed_by_id=user.id, previous_status="operational", new_status="under_maintenance", reason="Scheduled preventive maintenance")

    db_session.add(record)
    db_session.flush()

    return record


@pytest.fixture
def assessment(db_session, equipment, user):
    factors = [Decimal("75"), Decimal("50"), Decimal("60"), Decimal("40")]
    score = RiskAssessment.calculate_score(*factors)

    record = RiskAssessment(equipment_id=equipment.id, assessed_by_id=user.id, criticality_score=factors[0], breakdown_score=factors[1], overdue_score=factors[2], age_score=factors[3], risk_score=score, risk_level=RiskAssessment.classify_score(score))

    db_session.add(record)
    db_session.flush()

    return record


def test_history_creation(history):
    assert isinstance(history.id, UUID)
    assert history.previous_status == "operational"
    assert history.new_status == "under_maintenance"
    assert history.reason == "Scheduled preventive maintenance"
    assert history.changed_at is not None


def test_history_relationships(history, equipment, user):
    assert history.equipment.id == equipment.id
    assert history.changed_by.id == user.id


@pytest.mark.parametrize("previous,new", [
    ("operational", "under_maintenance"),
    ("operational", "out_of_service"),
    ("under_maintenance", "operational"),
    ("under_maintenance", "out_of_service"),
    ("out_of_service", "under_maintenance"),
    ("out_of_service", "operational"),
    ("operational", "decommissioned"),
    ("out_of_service", "decommissioned")
])
def test_distinct_status_values(db_session, equipment, user, previous, new):
    record = EquipmentStatusHistory(equipment_id=equipment.id, changed_by_id=user.id, previous_status=previous, new_status=new, reason="Administrative status update")

    db_session.add(record)
    db_session.flush()

    assert record.previous_status == previous
    assert record.new_status == new


@pytest.mark.parametrize("field", ["previous_status", "new_status"])
def test_invalid_history_status(db_session, history, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(history, field, "invalid")
            db_session.flush()


@pytest.mark.parametrize("status", [
    "operational",
    "under_maintenance",
    "out_of_service",
    "decommissioned"
])
def test_identical_status_rejected(db_session, history, status):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            history.previous_status = status
            history.new_status = status

            db_session.flush()


@pytest.mark.parametrize("reason", ["", " ", "   "])
def test_empty_history_reason(db_session, history, reason):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            history.reason = reason
            db_session.flush()


def test_optional_history_notes(db_session, history):
    assert history.notes is None

    history.notes = "Additional maintenance details"

    db_session.flush()
    db_session.refresh(history)

    assert history.notes == "Additional maintenance details"


@pytest.mark.parametrize("field", ["equipment_id", "changed_by_id"])
def test_invalid_history_foreign_key(db_session, history, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(history, field, uuid4())
            db_session.flush()


def test_history_equipment_deletion_restricted(db_session, history, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(equipment)
            db_session.flush()


def test_history_user_deletion_restricted(db_session, history, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(user)
            db_session.flush()


def test_history_timezone_awareness(history):
    assert history.changed_at.utcoffset() is not None
    assert history.created_at.utcoffset() is not None


def test_multiple_history_records(db_session, equipment, user):
    timestamp = datetime.now(timezone.utc)

    transitions = [
        ("operational", "under_maintenance"),
        ("under_maintenance", "out_of_service"),
        ("out_of_service", "operational")
    ]

    for index, (previous, new) in enumerate(transitions):
        record = EquipmentStatusHistory(equipment_id=equipment.id, changed_by_id=user.id, previous_status=previous, new_status=new, reason=f"Status change {index + 1}", changed_at=timestamp + timedelta(hours=index))

        db_session.add(record)

    db_session.flush()

    records = db_session.scalars(select(EquipmentStatusHistory).where(EquipmentStatusHistory.equipment_id == equipment.id).order_by(EquipmentStatusHistory.changed_at)).all()

    assert len(records) == 3
    assert [(record.previous_status, record.new_status) for record in records] == transitions


def test_manual_status_update_workflow(db_session, equipment, user):
    original_status = equipment.status

    record = EquipmentStatusHistory(equipment_id=equipment.id, changed_by_id=user.id, previous_status=original_status, new_status="under_maintenance", reason="Maintenance initiated")

    equipment.status = "under_maintenance"

    db_session.add(record)
    db_session.flush()
    db_session.refresh(equipment)

    assert record.previous_status == original_status
    assert record.new_status == equipment.status


def test_status_update_transaction_rollback(db_session, equipment, user):
    original_status = equipment.status
    transaction = db_session.begin_nested()

    record = EquipmentStatusHistory(equipment_id=equipment.id, changed_by_id=user.id, previous_status=original_status, new_status="under_maintenance", reason="Rollback verification")

    equipment.status = "under_maintenance"

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    transaction.rollback()

    db_session.refresh(equipment)

    assert equipment.status == original_status
    assert db_session.get(EquipmentStatusHistory, identifier) is None


def test_assessment_creation(assessment):
    assert isinstance(assessment.id, UUID)
    assert assessment.risk_score == Decimal("59.25")
    assert assessment.risk_level == "high"
    assert assessment.assessment_source == "rule_based"


def test_assessment_relationships(assessment, equipment, user):
    assert assessment.equipment.id == equipment.id

    assessed_by = assessment.assessed_by

    assert assessed_by is not None
    assert assessed_by.id == user.id


def test_automated_assessment_without_user(db_session, assessment):
    assessment.assessed_by_id = None

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.assessed_by_id is None
    assert assessment.assessed_by is None


@pytest.mark.parametrize("factors,expected", [
    (("0", "0", "0", "0"), "0.00"),
    (("100", "100", "100", "100"), "100.00"),
    (("75", "50", "60", "40"), "59.25"),
    (("100", "0", "0", "0"), "35.00"),
    (("0", "100", "0", "0"), "30.00"),
    (("0", "0", "100", "0"), "20.00"),
    (("0", "0", "0", "100"), "15.00"),
    (("33.33", "66.67", "12.34", "98.76"), "48.95"),
    (("24.99", "49.99", "74.99", "99.99"), "53.74"),
    (("0.10", "0.20", "0.30", "0.40"), "0.22"),
    (("0", "0", "0", "0.10"), "0.02"),
    (("0.005", "0", "0", "0"), "0.00")
])
def test_weighted_risk_calculation(factors, expected):
    values = tuple(map(Decimal, factors))

    assert RiskAssessment.calculate_score(*values) == Decimal(expected)


@pytest.mark.parametrize("score,expected", [
    ("0", "low"),
    ("24.99", "low"),
    ("25", "medium"),
    ("49.99", "medium"),
    ("50", "high"),
    ("74.99", "high"),
    ("75", "critical"),
    ("100", "critical")
])
def test_risk_classification(score, expected):
    assert RiskAssessment.classify_score(Decimal(score)) == expected


@pytest.mark.parametrize("invalid", ["-0.01", "100.01", "NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize("position", [0, 1, 2, 3])
def test_invalid_calculation_factor(invalid, position):
    factors = [Decimal("50")] * 4
    factors[position] = Decimal(invalid)

    with pytest.raises(ValueError):
        RiskAssessment.calculate_score(*factors)


@pytest.mark.parametrize("invalid", ["-0.01", "100.01", "NaN", "Infinity", "-Infinity"])
def test_invalid_classification_score(invalid):
    with pytest.raises(ValueError):
        RiskAssessment.classify_score(Decimal(invalid))


@pytest.mark.parametrize("field", [
    "criticality_score",
    "breakdown_score",
    "overdue_score",
    "age_score",
    "risk_score"
])
@pytest.mark.parametrize("invalid", ["-0.01", "100.01", "NaN"])
def test_database_score_range(db_session, assessment, field, invalid):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(assessment, field, Decimal(invalid))
            db_session.flush()


@pytest.mark.parametrize("score,level", [
    ("0", "low"),
    ("24.99", "low"),
    ("25", "medium"),
    ("49.99", "medium"),
    ("50", "high"),
    ("74.99", "high"),
    ("75", "critical"),
    ("100", "critical")
])
def test_database_classification_boundaries(db_session, assessment, score, level):
    value = Decimal(score)

    assessment.criticality_score = value
    assessment.breakdown_score = value
    assessment.overdue_score = value
    assessment.age_score = value
    assessment.risk_score = value
    assessment.risk_level = level

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.risk_score == value
    assert assessment.risk_level == level


def test_inconsistent_weighted_score(db_session, assessment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assessment.risk_score = Decimal("60.00")
            db_session.flush()


@pytest.mark.parametrize("level", ["low", "medium", "critical", "invalid"])
def test_inconsistent_risk_level(db_session, assessment, level):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            assessment.risk_level = level
            db_session.flush()


@pytest.mark.parametrize("field", [
    "criticality_score",
    "breakdown_score",
    "overdue_score",
    "age_score"
])
def test_factor_change_requires_recalculation(db_session, assessment, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(assessment, field, Decimal("0"))
            db_session.flush()


def test_valid_risk_recalculation(db_session, assessment):
    assessment.breakdown_score = Decimal("80")

    score = RiskAssessment.calculate_score(assessment.criticality_score, assessment.breakdown_score, assessment.overdue_score, assessment.age_score)

    assessment.risk_score = score
    assessment.risk_level = RiskAssessment.classify_score(score)

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.risk_score == Decimal("68.25")
    assert assessment.risk_level == "high"


def test_database_decimal_rounding(db_session, assessment):
    assessment.criticality_score = Decimal("0")
    assessment.breakdown_score = Decimal("0")
    assessment.overdue_score = Decimal("0")
    assessment.age_score = Decimal("0.10")
    assessment.risk_score = Decimal("0.02")
    assessment.risk_level = "low"

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.risk_score == Decimal("0.02")


def test_database_factor_precision(db_session, assessment):
    assessment.criticality_score = Decimal("33.335")
    assessment.breakdown_score = Decimal("66.675")
    assessment.overdue_score = Decimal("12.345")
    assessment.age_score = Decimal("98.765")

    score = RiskAssessment.calculate_score(assessment.criticality_score, assessment.breakdown_score, assessment.overdue_score, assessment.age_score)

    assessment.risk_score = score
    assessment.risk_level = RiskAssessment.classify_score(score)

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.criticality_score == Decimal("33.34")
    assert assessment.breakdown_score == Decimal("66.68")
    assert assessment.overdue_score == Decimal("12.35")
    assert assessment.age_score == Decimal("98.77")
    assert assessment.risk_score == score


@pytest.mark.parametrize("field", ["equipment_id", "assessed_by_id"])
def test_invalid_assessment_foreign_key(db_session, assessment, field):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            setattr(assessment, field, uuid4())
            db_session.flush()


def test_assessment_equipment_deletion_restricted(db_session, assessment, equipment):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(equipment)
            db_session.flush()


def test_assessment_user_deletion_restricted(db_session, assessment, user):
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(user)
            db_session.flush()


def test_assessment_optional_fields(db_session, assessment):
    assert assessment.recommendations is None
    assert assessment.notes is None

    assessment.recommendations = "Prioritize preventive maintenance review"
    assessment.notes = "Synthetic assessment"

    db_session.flush()
    db_session.refresh(assessment)

    assert assessment.recommendations == "Prioritize preventive maintenance review"
    assert assessment.notes == "Synthetic assessment"


def test_assessment_timezone_awareness(assessment):
    assert assessment.assessed_at.utcoffset() is not None
    assert assessment.created_at.utcoffset() is not None


def test_multiple_historical_assessments(db_session, equipment, user):
    timestamp = datetime.now(timezone.utc)
    scores = [Decimal("25"), Decimal("50"), Decimal("75")]

    for index, score in enumerate(scores):
        record = RiskAssessment(equipment_id=equipment.id, assessed_by_id=user.id, criticality_score=score, breakdown_score=score, overdue_score=score, age_score=score, risk_score=score, risk_level=RiskAssessment.classify_score(score), assessed_at=timestamp + timedelta(days=index))

        db_session.add(record)

    db_session.flush()

    records = db_session.scalars(select(RiskAssessment).where(RiskAssessment.equipment_id == equipment.id).order_by(RiskAssessment.assessed_at)).all()

    assert len(records) == 3
    assert [record.risk_score for record in records] == scores
    assert [record.risk_level for record in records] == ["medium", "high", "critical"]


def test_assessment_transaction_rollback(db_session, equipment, user):
    transaction = db_session.begin_nested()
    score = Decimal("50")

    record = RiskAssessment(equipment_id=equipment.id, assessed_by_id=user.id, criticality_score=score, breakdown_score=score, overdue_score=score, age_score=score, risk_score=score, risk_level="high")

    db_session.add(record)
    db_session.flush()

    identifier = record.id

    assert db_session.get(RiskAssessment, identifier) is not None

    transaction.rollback()

    assert db_session.get(RiskAssessment, identifier) is None
