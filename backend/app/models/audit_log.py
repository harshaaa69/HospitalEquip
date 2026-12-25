from datetime import datetime
from typing import Any
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.user import User


class AuditLog(Base):
    __tablename__ = "audit_logs"

    __table_args__ = (
        CheckConstraint("action IN ('create', 'update', 'delete', 'login', 'logout', 'login_failed', 'assign', 'status_change', 'approve', 'reject', 'export', 'token_refresh', 'token_revoke')", name="ck_audit_log_action"),
        CheckConstraint("outcome IN ('success', 'failure')", name="ck_audit_log_outcome"),
        CheckConstraint("length(trim(entity_type)) > 0", name="ck_audit_log_entity_type"),
        CheckConstraint("length(trim(description)) > 0", name="ck_audit_log_description"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    previous_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    new_values: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str] = mapped_column(String(20), default="success", server_default="success", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    user: Mapped[User | None] = relationship()
