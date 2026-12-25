from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'd038d9e53906'
down_revision: Union[str, Sequence[str], None] = '250da60325af'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('service_requests',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('request_code', sa.String(length=50), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('reported_by_id', sa.Uuid(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('priority', sa.String(length=20), server_default='medium', nullable=False),
    sa.Column('status', sa.String(length=30), server_default='open', nullable=False),
    sa.Column('reported_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_by_id', sa.Uuid(), nullable=True),
    sa.Column('resolution_summary', sa.Text(), nullable=True),
    sa.Column('cancellation_reason', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name='ck_service_request_priority'),
    sa.CheckConstraint("status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)", name='ck_service_request_cancellation'),
    sa.CheckConstraint("status != 'closed' OR (closed_at IS NOT NULL AND closed_by_id IS NOT NULL)", name='ck_service_request_closure'),
    sa.CheckConstraint("status IN ('open', 'assigned', 'in_progress', 'on_hold', 'resolved', 'closed', 'cancelled')", name='ck_service_request_status'),
    sa.CheckConstraint("status NOT IN ('resolved', 'closed') OR (resolved_at IS NOT NULL AND resolution_summary IS NOT NULL AND length(trim(resolution_summary)) > 0)", name='ck_service_request_resolution'),
    sa.CheckConstraint('closed_at IS NULL OR (resolved_at IS NOT NULL AND closed_at >= resolved_at)', name='ck_service_request_closure_date'),
    sa.CheckConstraint('resolved_at IS NULL OR resolved_at >= reported_at', name='ck_service_request_resolution_date'),
    sa.ForeignKeyConstraint(['closed_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reported_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('request_code')
    )
    op.create_index(op.f('ix_service_requests_closed_by_id'), 'service_requests', ['closed_by_id'], unique=False)
    op.create_index(op.f('ix_service_requests_equipment_id'), 'service_requests', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_service_requests_priority'), 'service_requests', ['priority'], unique=False)
    op.create_index(op.f('ix_service_requests_reported_at'), 'service_requests', ['reported_at'], unique=False)
    op.create_index(op.f('ix_service_requests_reported_by_id'), 'service_requests', ['reported_by_id'], unique=False)
    op.create_index(op.f('ix_service_requests_status'), 'service_requests', ['status'], unique=False)
    op.create_table('service_assignments',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('service_request_id', sa.Uuid(), nullable=False),
    sa.Column('technician_id', sa.Uuid(), nullable=False),
    sa.Column('assigned_by_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.String(length=30), server_default='assigned', nullable=False),
    sa.Column('assigned_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('assignment_notes', sa.Text(), nullable=True),
    sa.Column('work_summary', sa.Text(), nullable=True),
    sa.Column('termination_reason', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(status IN ('completed', 'reassigned', 'cancelled') AND ended_at IS NOT NULL) OR (status IN ('assigned', 'accepted', 'in_progress', 'on_hold') AND ended_at IS NULL)", name='ck_service_assignment_completion'),
    sa.CheckConstraint("status IN ('assigned', 'accepted', 'in_progress', 'on_hold', 'completed', 'reassigned', 'cancelled')", name='ck_service_assignment_status'),
    sa.CheckConstraint("status NOT IN ('accepted', 'in_progress', 'on_hold', 'completed') OR accepted_at IS NOT NULL", name='ck_service_assignment_acceptance'),
    sa.CheckConstraint("status NOT IN ('in_progress', 'on_hold', 'completed') OR started_at IS NOT NULL", name='ck_service_assignment_start'),
    sa.CheckConstraint("status NOT IN ('reassigned', 'cancelled') OR (termination_reason IS NOT NULL AND length(trim(termination_reason)) > 0)", name='ck_service_assignment_termination'),
    sa.CheckConstraint('accepted_at IS NULL OR accepted_at >= assigned_at', name='ck_service_assignment_acceptance_date'),
    sa.CheckConstraint('ended_at IS NULL OR (ended_at >= assigned_at AND (started_at IS NULL OR ended_at >= started_at) AND (accepted_at IS NULL OR ended_at >= accepted_at))', name='ck_service_assignment_end_date'),
    sa.CheckConstraint('started_at IS NULL OR (accepted_at IS NOT NULL AND started_at >= accepted_at)', name='ck_service_assignment_start_date'),
    sa.ForeignKeyConstraint(['assigned_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['service_request_id'], ['service_requests.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['technician_id'], ['users.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_service_assignments_assigned_by_id'), 'service_assignments', ['assigned_by_id'], unique=False)
    op.create_index(op.f('ix_service_assignments_service_request_id'), 'service_assignments', ['service_request_id'], unique=False)
    op.create_index(op.f('ix_service_assignments_status'), 'service_assignments', ['status'], unique=False)
    op.create_index(op.f('ix_service_assignments_technician_id'), 'service_assignments', ['technician_id'], unique=False)
    op.create_index('uq_service_assignments_active_request', 'service_assignments', ['service_request_id'], unique=True, postgresql_where=sa.text('ended_at IS NULL'))


def downgrade() -> None:
    op.drop_index('uq_service_assignments_active_request', table_name='service_assignments', postgresql_where=sa.text('ended_at IS NULL'))
    op.drop_index(op.f('ix_service_assignments_technician_id'), table_name='service_assignments')
    op.drop_index(op.f('ix_service_assignments_status'), table_name='service_assignments')
    op.drop_index(op.f('ix_service_assignments_service_request_id'), table_name='service_assignments')
    op.drop_index(op.f('ix_service_assignments_assigned_by_id'), table_name='service_assignments')
    op.drop_table('service_assignments')
    op.drop_index(op.f('ix_service_requests_status'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_reported_by_id'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_reported_at'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_priority'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_equipment_id'), table_name='service_requests')
    op.drop_index(op.f('ix_service_requests_closed_by_id'), table_name='service_requests')
    op.drop_table('service_requests')
