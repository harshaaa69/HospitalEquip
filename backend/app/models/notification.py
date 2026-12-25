from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, CheckConstraint, Uuid, func, false
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.user import User


class Notification(Base):
    __tablename__ = "notifications"

    __table_args__ = (
        CheckConstraint("notification_type IN ('maintenance_due', 'maintenance_overdue', 'service_request', 'technician_assignment', 'service_update', 'contract_expiry', 'risk_alert', 'system')", name="ck_notification_type"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name="ck_notification_priority"),
        CheckConstraint("length(trim(title)) > 0", name="ck_notification_title"),
        CheckConstraint("length(trim(message)) > 0", name="ck_notification_message"),
        CheckConstraint("(is_read = true AND read_at IS NOT NULL) OR (is_read = false AND read_at IS NULL)", name="ck_notification_read_status"),
        CheckConstraint("read_at IS NULL OR read_at >= created_at", name="ck_notification_read_date"),
        CheckConstraint("(reference_type IS NULL AND reference_id IS NULL) OR (reference_type IS NOT NULL AND reference_id IS NOT NULL)", name="ck_notification_reference"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    notification_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", server_default="medium", nullable=False, index=True)
    reference_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    user: Mapped[User] = relationship()
