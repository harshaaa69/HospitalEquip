from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Numeric, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.user import User
from backend.app.models.vendor import Vendor
from backend.app.models.service_request import ServiceRequest
from backend.app.models.maintenance_schedule import MaintenanceSchedule


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    __table_args__ = (
        CheckConstraint("maintenance_type IN ('preventive', 'corrective')", name="ck_maintenance_record_type"),
        CheckConstraint("(maintenance_type = 'preventive' AND maintenance_schedule_id IS NOT NULL AND service_request_id IS NULL) OR (maintenance_type = 'corrective' AND service_request_id IS NOT NULL AND maintenance_schedule_id IS NULL)", name="ck_maintenance_record_source"),
        CheckConstraint("completed_at >= started_at", name="ck_maintenance_record_dates"),
        CheckConstraint("(downtime_started_at IS NULL AND downtime_ended_at IS NULL) OR (downtime_started_at IS NOT NULL AND downtime_ended_at IS NOT NULL AND downtime_ended_at >= downtime_started_at)", name="ck_maintenance_record_downtime"),
        CheckConstraint("labor_cost >= 0", name="ck_maintenance_record_labor_cost"),
        CheckConstraint("parts_cost >= 0", name="ck_maintenance_record_parts_cost"),
        CheckConstraint("other_cost >= 0", name="ck_maintenance_record_other_cost"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_maintenance_record_work"),
        CheckConstraint("outcome IN ('resolved', 'partially_resolved', 'unresolved')", name="ck_maintenance_record_outcome"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    record_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    maintenance_schedule_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("maintenance_schedules.id", ondelete="RESTRICT"), nullable=True, index=True)
    service_request_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("service_requests.id", ondelete="RESTRICT"), nullable=True, index=True)
    performed_by_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    vendor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("vendors.id", ondelete="RESTRICT"), nullable=True, index=True)
    maintenance_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    downtime_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    downtime_ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    spare_parts_used: Mapped[str | None] = mapped_column(Text, nullable=True)
    labor_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), server_default="0.00", nullable=False)
    parts_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), server_default="0.00", nullable=False)
    other_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), server_default="0.00", nullable=False)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    maintenance_schedule: Mapped[MaintenanceSchedule | None] = relationship()
    service_request: Mapped[ServiceRequest | None] = relationship()
    performed_by: Mapped[User] = relationship()
    vendor: Mapped[Vendor | None] = relationship()

    @property
    def total_cost(self) -> Decimal:
        return self.labor_cost + self.parts_cost + self.other_cost

    @property
    def maintenance_duration_minutes(self) -> float:
        return (self.completed_at - self.started_at).total_seconds() / 60

    @property
    def downtime_minutes(self) -> float | None:
        if self.downtime_started_at is None or self.downtime_ended_at is None:
            return None

        return (self.downtime_ended_at - self.downtime_started_at).total_seconds() / 60
