from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'c8f5cbdcb75a'
down_revision: Union[str, Sequence[str], None] = '2bf3cb548737'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('equipment_status_history',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('changed_by_id', sa.Uuid(), nullable=False),
    sa.Column('previous_status', sa.String(length=30), nullable=False),
    sa.Column('new_status', sa.String(length=30), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('changed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("new_status IN ('operational', 'under_maintenance', 'out_of_service', 'decommissioned')", name='ck_equipment_history_new_status'),
    sa.CheckConstraint("previous_status IN ('operational', 'under_maintenance', 'out_of_service', 'decommissioned')", name='ck_equipment_history_previous_status'),
    sa.CheckConstraint('length(trim(reason)) > 0', name='ck_equipment_history_reason'),
    sa.CheckConstraint('previous_status != new_status', name='ck_equipment_history_status_change'),
    sa.ForeignKeyConstraint(['changed_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_equipment_status_history_changed_at'), 'equipment_status_history', ['changed_at'], unique=False)
    op.create_index(op.f('ix_equipment_status_history_changed_by_id'), 'equipment_status_history', ['changed_by_id'], unique=False)
    op.create_index(op.f('ix_equipment_status_history_equipment_id'), 'equipment_status_history', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_equipment_status_history_new_status'), 'equipment_status_history', ['new_status'], unique=False)
    op.create_table('risk_assessments',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('equipment_id', sa.Uuid(), nullable=False),
    sa.Column('assessed_by_id', sa.Uuid(), nullable=True),
    sa.Column('criticality_score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('breakdown_score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('overdue_score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('age_score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('risk_score', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('risk_level', sa.String(length=20), nullable=False),
    sa.Column('assessment_source', sa.String(length=30), server_default='rule_based', nullable=False),
    sa.Column('recommendations', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('assessed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(risk_level = 'low' AND risk_score < 25) OR (risk_level = 'medium' AND risk_score >= 25 AND risk_score < 50) OR (risk_level = 'high' AND risk_score >= 50 AND risk_score < 75) OR (risk_level = 'critical' AND risk_score >= 75)", name='ck_risk_level_consistency'),
    sa.CheckConstraint("risk_level IN ('low', 'medium', 'high', 'critical')", name='ck_risk_level'),
    sa.CheckConstraint('age_score BETWEEN 0 AND 100', name='ck_risk_age_score'),
    sa.CheckConstraint('breakdown_score BETWEEN 0 AND 100', name='ck_risk_breakdown_score'),
    sa.CheckConstraint('criticality_score BETWEEN 0 AND 100', name='ck_risk_criticality_score'),
    sa.CheckConstraint('overdue_score BETWEEN 0 AND 100', name='ck_risk_overdue_score'),
    sa.CheckConstraint('risk_score = round(criticality_score * 0.35 + breakdown_score * 0.30 + overdue_score * 0.20 + age_score * 0.15, 2)', name='ck_risk_score_consistency'),
    sa.CheckConstraint('risk_score BETWEEN 0 AND 100', name='ck_risk_total_score'),
    sa.ForeignKeyConstraint(['assessed_by_id'], ['users.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_risk_assessments_assessed_at'), 'risk_assessments', ['assessed_at'], unique=False)
    op.create_index(op.f('ix_risk_assessments_assessed_by_id'), 'risk_assessments', ['assessed_by_id'], unique=False)
    op.create_index(op.f('ix_risk_assessments_equipment_id'), 'risk_assessments', ['equipment_id'], unique=False)
    op.create_index(op.f('ix_risk_assessments_risk_level'), 'risk_assessments', ['risk_level'], unique=False)
    op.create_index(op.f('ix_risk_assessments_risk_score'), 'risk_assessments', ['risk_score'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_risk_assessments_risk_score'), table_name='risk_assessments')
    op.drop_index(op.f('ix_risk_assessments_risk_level'), table_name='risk_assessments')
    op.drop_index(op.f('ix_risk_assessments_equipment_id'), table_name='risk_assessments')
    op.drop_index(op.f('ix_risk_assessments_assessed_by_id'), table_name='risk_assessments')
    op.drop_index(op.f('ix_risk_assessments_assessed_at'), table_name='risk_assessments')
    op.drop_table('risk_assessments')
    op.drop_index(op.f('ix_equipment_status_history_new_status'), table_name='equipment_status_history')
    op.drop_index(op.f('ix_equipment_status_history_equipment_id'), table_name='equipment_status_history')
    op.drop_index(op.f('ix_equipment_status_history_changed_by_id'), table_name='equipment_status_history')
    op.drop_index(op.f('ix_equipment_status_history_changed_at'), table_name='equipment_status_history')
    op.drop_table('equipment_status_history')
