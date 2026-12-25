from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, CheckConstraint, Index, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.service_request import ServiceRequest
from backend.app.models.user import User


class ServiceAssignment(Base):
    __tablename__ = "service_assignments"

    __table_args__ = (
        CheckConstraint("status IN ('assigned', 'accepted', 'in_progress', 'on_hold', 'completed', 'reassigned', 'cancelled')", name="ck_service_assignment_status"),
        CheckConstraint("accepted_at IS NULL OR accepted_at >= assigned_at", name="ck_service_assignment_acceptance_date"),
        CheckConstraint("started_at IS NULL OR (accepted_at IS NOT NULL AND started_at >= accepted_at)", name="ck_service_assignment_start_date"),
        CheckConstraint("ended_at IS NULL OR (ended_at >= assigned_at AND (started_at IS NULL OR ended_at >= started_at) AND (accepted_at IS NULL OR ended_at >= accepted_at))", name="ck_service_assignment_end_date"),
        CheckConstraint("status NOT IN ('accepted', 'in_progress', 'on_hold', 'completed') OR accepted_at IS NOT NULL", name="ck_service_assignment_acceptance"),
        CheckConstraint("status NOT IN ('in_progress', 'on_hold', 'completed') OR started_at IS NOT NULL", name="ck_service_assignment_start"),
        CheckConstraint("(status IN ('completed', 'reassigned', 'cancelled') AND ended_at IS NOT NULL) OR (status IN ('assigned', 'accepted', 'in_progress', 'on_hold') AND ended_at IS NULL)", name="ck_service_assignment_completion"),
        CheckConstraint("status NOT IN ('reassigned', 'cancelled') OR (termination_reason IS NOT NULL AND length(trim(termination_reason)) > 0)", name="ck_service_assignment_termination"),
        Index("uq_service_assignments_active_request", "service_request_id", unique=True, postgresql_where=text("ended_at IS NULL")),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    service_request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("service_requests.id", ondelete="RESTRICT"), nullable=False, index=True)
    technician_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_by_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default="assigned", server_default="assigned", nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    assignment_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    work_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    termination_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    service_request: Mapped[ServiceRequest] = relationship()
    technician: Mapped[User] = relationship(foreign_keys=[technician_id])
    assigned_by: Mapped[User] = relationship(foreign_keys=[assigned_by_id])
