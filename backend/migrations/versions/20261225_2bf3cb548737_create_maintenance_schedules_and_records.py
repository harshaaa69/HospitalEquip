from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '2bf3cb548737'
down_revision: Union[str, Sequence[str], None] = 'd038d9e53906'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('maintenance_schedules',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('schedule_code', sa.String(length=50), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('created_by_id', sa.Uuid(), nullable=False),
    sa.Column('technician_id', sa.Uuid(), nullable=True),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('frequency_days', sa.Integer(), nullable=True),
    sa.Column('due_date', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=30), server_default='scheduled', nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancellation_reason', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)", name='ck_maintenance_schedule_cancellation'),
    sa.CheckConstraint("status != 'completed' OR completed_at IS NOT NULL", name='ck_maintenance_schedule_completion'),
    sa.CheckConstraint("status IN ('scheduled', 'in_progress', 'completed', 'cancelled')", name='ck_maintenance_schedule_status'),
    sa.CheckConstraint("status NOT IN ('in_progress', 'completed') OR started_at IS NOT NULL", name='ck_maintenance_schedule_start'),
    sa.CheckConstraint('completed_at IS NULL OR (started_at IS NOT NULL AND completed_at >= started_at)', name='ck_maintenance_schedule_completion_date'),
    sa.CheckConstraint('frequency_days IS NULL OR frequency_days > 0', name='ck_maintenance_schedule_frequency'),
    sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['technician_id'], ['users.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('schedule_code')
    )
    op.create_index(op.f('ix_maintenance_schedules_created_by_id'), 'maintenance_schedules', ['created_by_id'], unique=False)
    op.create_index(op.f('ix_maintenance_schedules_due_date'), 'maintenance_schedules', ['due_date'], unique=False)
    op.create_index(op.f('ix_maintenance_schedules_equipment_id'), 'maintenance_schedules', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_maintenance_schedules_status'), 'maintenance_schedules', ['status'], unique=False)
    op.create_index(op.f('ix_maintenance_schedules_technician_id'), 'maintenance_schedules', ['technician_id'], unique=False)
    op.create_table('maintenance_records',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('record_code', sa.String(length=50), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('maintenance_schedule_id', sa.Uuid(), nullable=True),
    sa.Column('service_request_id', sa.Uuid(), nullable=True),
    sa.Column('performed_by_id', sa.Uuid(), nullable=False),
    sa.Column('vendor_id', sa.Uuid(), nullable=True),
    sa.Column('maintenance_type', sa.String(length=20), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('downtime_started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('downtime_ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('findings', sa.Text(), nullable=True),
    sa.Column('work_performed', sa.Text(), nullable=False),
    sa.Column('spare_parts_used', sa.Text(), nullable=True),
    sa.Column('labor_cost', sa.Numeric(precision=14, scale=2), server_default='0.00', nullable=False),
    sa.Column('parts_cost', sa.Numeric(precision=14, scale=2), server_default='0.00', nullable=False),
    sa.Column('other_cost', sa.Numeric(precision=14, scale=2), server_default='0.00', nullable=False),
    sa.Column('outcome', sa.String(length=30), nullable=False),
    sa.Column('recommendations', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(maintenance_type = 'preventive' AND maintenance_schedule_id IS NOT NULL AND service_request_id IS NULL) OR (maintenance_type = 'corrective' AND service_request_id IS NOT NULL AND maintenance_schedule_id IS NULL)", name='ck_maintenance_record_source'),
    sa.CheckConstraint("maintenance_type IN ('preventive', 'corrective')", name='ck_maintenance_record_type'),
    sa.CheckConstraint("outcome IN ('resolved', 'partially_resolved', 'unresolved')", name='ck_maintenance_record_outcome'),
    sa.CheckConstraint('(downtime_started_at IS NULL AND downtime_ended_at IS NULL) OR (downtime_started_at IS NOT NULL AND downtime_ended_at IS NOT NULL AND downtime_ended_at >= downtime_started_at)', name='ck_maintenance_record_downtime'),
    sa.CheckConstraint('completed_at >= started_at', name='ck_maintenance_record_dates'),
    sa.CheckConstraint('labor_cost >= 0', name='ck_maintenance_record_labor_cost'),
    sa.CheckConstraint('length(trim(work_performed)) > 0', name='ck_maintenance_record_work'),
    sa.CheckConstraint('other_cost >= 0', name='ck_maintenance_record_other_cost'),
    sa.CheckConstraint('parts_cost >= 0', name='ck_maintenance_record_parts_cost'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['maintenance_schedule_id'], ['maintenance_schedules.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['performed_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['service_request_id'], ['service_requests.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['vendor_id'], ['vendors.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('record_code')
    )
    op.create_index(op.f('ix_maintenance_records_completed_at'), 'maintenance_records', ['completed_at'], unique=False)
    op.create_index(op.f('ix_maintenance_records_equipment_id'), 'maintenance_records', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_maintenance_records_maintenance_schedule_id'), 'maintenance_records', ['maintenance_schedule_id'], unique=False)
    op.create_index(op.f('ix_maintenance_records_maintenance_type'), 'maintenance_records', ['maintenance_type'], unique=False)
    op.create_index(op.f('ix_maintenance_records_outcome'), 'maintenance_records', ['outcome'], unique=False)
    op.create_index(op.f('ix_maintenance_records_performed_by_id'), 'maintenance_records', ['performed_by_id'], unique=False)
    op.create_index(op.f('ix_maintenance_records_service_request_id'), 'maintenance_records', ['service_request_id'], unique=False)
    op.create_index(op.f('ix_maintenance_records_vendor_id'), 'maintenance_records', ['vendor_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_maintenance_records_vendor_id'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_service_request_id'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_performed_by_id'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_outcome'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_maintenance_type'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_maintenance_schedule_id'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_equipment_id'), table_name='maintenance_records')
    op.drop_index(op.f('ix_maintenance_records_completed_at'), table_name='maintenance_records')
    op.drop_table('maintenance_records')
    op.drop_index(op.f('ix_maintenance_schedules_technician_id'), table_name='maintenance_schedules')
    op.drop_index(op.f('ix_maintenance_schedules_status'), table_name='maintenance_schedules')
    op.drop_index(op.f('ix_maintenance_schedules_equipment_id'), table_name='maintenance_schedules')
    op.drop_index(op.f('ix_maintenance_schedules_due_date'), table_name='maintenance_schedules')
    op.drop_index(op.f('ix_maintenance_schedules_created_by_id'), table_name='maintenance_schedules')
    op.drop_table('maintenance_schedules')
