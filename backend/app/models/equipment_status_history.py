from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.user import User


class EquipmentStatusHistory(Base):
    __tablename__ = "equipment_status_history"

    __table_args__ = (
        CheckConstraint("previous_status IN ('operational', 'under_maintenance', 'out_of_service', 'decommissioned')", name="ck_equipment_history_previous_status"),
        CheckConstraint("new_status IN ('operational', 'under_maintenance', 'out_of_service', 'decommissioned')", name="ck_equipment_history_new_status"),
        CheckConstraint("previous_status != new_status", name="ck_equipment_history_status_change"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_equipment_history_reason"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    changed_by_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    previous_status: Mapped[str] = mapped_column(String(30), nullable=False)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    changed_by: Mapped[User] = relationship()
