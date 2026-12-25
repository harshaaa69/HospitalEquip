from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.user import User


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    __table_args__ = (
        CheckConstraint("token_hash ~ '^[0-9a-f]{64}$'", name="ck_refresh_token_hash"),
        CheckConstraint("expires_at > created_at", name="ck_refresh_token_expiry"),
        CheckConstraint("revoked_at IS NULL OR revoked_at >= created_at", name="ck_refresh_token_revocation_date"),
        CheckConstraint("last_used_at IS NULL OR (last_used_at >= created_at AND last_used_at < expires_at)", name="ck_refresh_token_last_used"),
        CheckConstraint("(revoked_at IS NULL AND revocation_reason IS NULL) OR (revoked_at IS NOT NULL AND revocation_reason IS NOT NULL AND length(trim(revocation_reason)) > 0)", name="ck_refresh_token_revocation"),
        CheckConstraint("parent_token_id IS NULL OR parent_token_id != id", name="ck_refresh_token_parent"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    family_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False, index=True)
    parent_token_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("refresh_tokens.id", ondelete="RESTRICT"), unique=True, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    revocation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped[User] = relationship()
    parent_token: Mapped["RefreshToken | None"] = relationship(remote_side=[id])

    @staticmethod
    def hash_token(token: str) -> str:
        if not token:
            raise ValueError("Refresh token cannot be empty")

        return sha256(token.encode("utf-8")).hexdigest()

    def is_expired(self, as_of: datetime) -> bool:
        return as_of >= self.expires_at

    def is_active(self, as_of: datetime) -> bool:
        return self.created_at <= as_of and self.revoked_at is None and not self.is_expired(as_of)
