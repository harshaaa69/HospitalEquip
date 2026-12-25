from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.equipment import Equipment
from backend.app.models.user import User


class ServiceRequest(Base):
    __tablename__ = "service_requests"

    __table_args__ = (
        CheckConstraint("status IN ('open', 'assigned', 'in_progress', 'on_hold', 'resolved', 'closed', 'cancelled')", name="ck_service_request_status"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name="ck_service_request_priority"),
        CheckConstraint("resolved_at IS NULL OR resolved_at >= reported_at", name="ck_service_request_resolution_date"),
        CheckConstraint("closed_at IS NULL OR (resolved_at IS NOT NULL AND closed_at >= resolved_at)", name="ck_service_request_closure_date"),
        CheckConstraint("status != 'closed' OR (closed_at IS NOT NULL AND closed_by_id IS NOT NULL)", name="ck_service_request_closure"),
        CheckConstraint("status NOT IN ('resolved', 'closed') OR (resolved_at IS NOT NULL AND resolution_summary IS NOT NULL AND length(trim(resolution_summary)) > 0)", name="ck_service_request_resolution"),
        CheckConstraint("status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)", name="ck_service_request_cancellation"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    request_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False, index=True)
    reported_by_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", server_default="medium", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default="open", server_default="open", nullable=False, index=True)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    resolution_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    equipment: Mapped[Equipment] = relationship()
    reported_by: Mapped[User] = relationship(foreign_keys=[reported_by_id])
    closed_by: Mapped[User | None] = relationship(foreign_keys=[closed_by_id])
