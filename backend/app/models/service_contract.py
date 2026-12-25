from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from sqlalchemy import String, Text, Date, DateTime, Numeric, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.vendor import Vendor


class ServiceContract(Base):
    __tablename__ = "service_contracts"

    __table_args__ = (
        CheckConstraint("contract_type IN ('warranty', 'amc', 'cmc')", name="ck_service_contract_type"),
        CheckConstraint("end_date >= start_date", name="ck_service_contract_dates"),
        CheckConstraint("contract_cost IS NULL OR contract_cost >= 0", name="ck_service_contract_cost"),
        CheckConstraint("cancelled_at IS NULL OR cancellation_reason IS NOT NULL", name="ck_service_contract_cancellation"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    vendor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("vendors.id", ondelete="RESTRICT"), nullable=True, index=True)
    contract_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    reference_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    contract_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    contract_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    coverage_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    exclusions: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    vendor: Mapped[Vendor | None] = relationship()

    def get_status(self, as_of: date) -> str:
        if self.cancelled_at is not None:
            return "cancelled"

        if as_of < self.start_date:
            return "upcoming"

        if as_of > self.end_date:
            return "expired"

        return "active"
