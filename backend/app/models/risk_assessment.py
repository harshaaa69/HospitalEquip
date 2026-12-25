from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Numeric, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.user import User


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    __table_args__ = (
        CheckConstraint("criticality_score BETWEEN 0 AND 100", name="ck_risk_criticality_score"),
        CheckConstraint("breakdown_score BETWEEN 0 AND 100", name="ck_risk_breakdown_score"),
        CheckConstraint("overdue_score BETWEEN 0 AND 100", name="ck_risk_overdue_score"),
        CheckConstraint("age_score BETWEEN 0 AND 100", name="ck_risk_age_score"),
        CheckConstraint("risk_score BETWEEN 0 AND 100", name="ck_risk_total_score"),
        CheckConstraint("risk_level IN ('low', 'medium', 'high', 'critical')", name="ck_risk_level"),
        CheckConstraint("risk_score = round(criticality_score * 0.35 + breakdown_score * 0.30 + overdue_score * 0.20 + age_score * 0.15, 2)", name="ck_risk_score_consistency"),
        CheckConstraint("(risk_level = 'low' AND risk_score < 25) OR (risk_level = 'medium' AND risk_score >= 25 AND risk_score < 50) OR (risk_level = 'high' AND risk_score >= 50 AND risk_score < 75) OR (risk_level = 'critical' AND risk_score >= 75)", name="ck_risk_level_consistency"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    assessed_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    criticality_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    breakdown_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    overdue_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    age_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    risk_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, index=True)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    assessment_source: Mapped[str] = mapped_column(String(30), default="rule_based", server_default="rule_based", nullable=False)
    recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    assessed_by: Mapped[User | None] = relationship()

    @staticmethod
    def calculate_score(criticality: Decimal, breakdown: Decimal, overdue: Decimal, age: Decimal) -> Decimal:
        values = [criticality, breakdown, overdue, age]

        if any(not value.is_finite() or value < 0 or value > 100 for value in values):
            raise ValueError("Risk factor scores must be between 0 and 100")

        values = [value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for value in values]

        weights = [Decimal("0.35"), Decimal("0.30"), Decimal("0.20"), Decimal("0.15")]

        return sum((value * weight for value, weight in zip(values, weights)), Decimal("0.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def classify_score(score: Decimal) -> str:
        if not score.is_finite() or score < 0 or score > 100:
            raise ValueError("Risk score must be between 0 and 100")

        if score >= 75:
            return "critical"

        if score >= 50:
            return "high"

        if score >= 25:
            return "medium"

        return "low"
