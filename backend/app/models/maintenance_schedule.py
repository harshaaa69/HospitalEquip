from datetime import date, datetime
from uuid import UUID, uuid4
from sqlalchemy import String, Text, Integer, Date, DateTime, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.user import User


class MaintenanceSchedule(Base):
    __tablename__ = "maintenance_schedules"

    __table_args__ = (
        CheckConstraint("status IN ('scheduled', 'in_progress', 'completed', 'cancelled')", name="ck_maintenance_schedule_status"),
        CheckConstraint("frequency_days IS NULL OR frequency_days > 0", name="ck_maintenance_schedule_frequency"),
        CheckConstraint("completed_at IS NULL OR (started_at IS NOT NULL AND completed_at >= started_at)", name="ck_maintenance_schedule_completion_date"),
        CheckConstraint("status NOT IN ('in_progress', 'completed') OR started_at IS NOT NULL", name="ck_maintenance_schedule_start"),
        CheckConstraint("status != 'completed' OR completed_at IS NOT NULL", name="ck_maintenance_schedule_completion"),
        CheckConstraint("status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)", name="ck_maintenance_schedule_cancellation"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    schedule_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_by_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    technician_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    frequency_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default="scheduled", server_default="scheduled", nullable=False, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    technician: Mapped[User | None] = relationship(foreign_keys=[technician_id])

    def is_overdue(self, as_of: date) -> bool:
        return self.status in {"scheduled", "in_progress"} and self.due_date < as_of
