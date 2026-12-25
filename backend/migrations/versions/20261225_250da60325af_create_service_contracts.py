from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '250da60325af'
down_revision: Union[str, Sequence[str], None] = 'e314ad57104a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('service_contracts',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('vendor_id', sa.Uuid(), nullable=True),
    sa.Column('contract_code', sa.String(length=50), nullable=False),
    sa.Column('reference_number', sa.String(length=100), nullable=True),
    sa.Column('contract_type', sa.String(length=20), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('contract_cost', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('coverage_details', sa.Text(), nullable=True),
    sa.Column('exclusions', sa.Text(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancellation_reason', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("contract_type IN ('warranty', 'amc', 'cmc')", name='ck_service_contract_type'),
    sa.CheckConstraint('cancelled_at IS NULL OR cancellation_reason IS NOT NULL', name='ck_service_contract_cancellation'),
    sa.CheckConstraint('contract_cost IS NULL OR contract_cost >= 0', name='ck_service_contract_cost'),
    sa.CheckConstraint('end_date >= start_date', name='ck_service_contract_dates'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['vendor_id'], ['vendors.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('contract_code')
    )
    op.create_index(op.f('ix_service_contracts_contract_type'), 'service_contracts', ['contract_type'], unique=False)
    op.create_index(op.f('ix_service_contracts_end_date'), 'service_contracts', ['end_date'], unique=False)
    op.create_index(op.f('ix_service_contracts_equipment_id'), 'service_contracts', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_service_contracts_start_date'), 'service_contracts', ['start_date'], unique=False)
    op.create_index(op.f('ix_service_contracts_vendor_id'), 'service_contracts', ['vendor_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_service_contracts_vendor_id'), table_name='service_contracts')
    op.drop_index(op.f('ix_service_contracts_start_date'), table_name='service_contracts')
    op.drop_index(op.f('ix_service_contracts_equipment_id'), table_name='service_contracts')
    op.drop_index(op.f('ix_service_contracts_end_date'), table_name='service_contracts')
    op.drop_index(op.f('ix_service_contracts_contract_type'), table_name='service_contracts')
    op.drop_table('service_contracts')
