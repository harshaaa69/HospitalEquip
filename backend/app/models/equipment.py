from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from sqlalchemy import String, Text, Date, DateTime, Numeric, ForeignKey, CheckConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base
from backend.app.models.department import Department
from backend.app.models.equipment_category import EquipmentCategory
from backend.app.models.vendor import Vendor


class Equipment(Base):
    __tablename__ = "equipment"

    __table_args__ = (
        CheckConstraint("status IN ('operational', 'under_maintenance', 'out_of_service', 'decommissioned')", name="ck_equipment_status"),
        CheckConstraint("criticality IN ('low', 'medium', 'high', 'critical')", name="ck_equipment_criticality"),
        CheckConstraint("purchase_cost IS NULL OR purchase_cost >= 0", name="ck_equipment_purchase_cost"),
        CheckConstraint("installation_date IS NULL OR purchase_date IS NULL OR installation_date >= purchase_date", name="ck_equipment_installation_date"),
        CheckConstraint("expected_replacement_date IS NULL OR installation_date IS NULL OR expected_replacement_date >= installation_date", name="ck_equipment_replacement_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    equipment_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    category_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    department_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    vendor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("vendors.id", ondelete="RESTRICT"), nullable=True, index=True)
    manufacturer: Mapped[str | None] = mapped_column(String(150), nullable=True)
    model_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    installation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    purchase_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    expected_replacement_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="operational", server_default="operational", nullable=False, index=True)
    criticality: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    category: Mapped[EquipmentCategory] = relationship()
    department: Mapped[Department] = relationship()
    vendor: Mapped[Vendor | None] = relationship()
