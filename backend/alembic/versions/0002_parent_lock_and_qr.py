"""Add payment_qr_data to institute_fee_accounts and parent_student_locks table.

Revision ID: 0002_parent_lock_and_qr
Revises: 0001_initial
Create Date: 2026-12-10
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_parent_lock_and_qr"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("institute_fee_accounts", sa.Column("payment_qr_data", sa.Text(), nullable=True))
    op.create_table(
        "parent_student_locks",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("institute_id", sa.Uuid(), sa.ForeignKey("institutes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parent_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("selected_student_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("change_otp_hash", sa.String(128), nullable=True),
        sa.Column("change_otp_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("institute_id", "parent_user_id", name="uq_parent_lock_inst_user"),
    )


def downgrade() -> None:
    op.drop_table("parent_student_locks")
    op.drop_column("institute_fee_accounts", "payment_qr_data")
