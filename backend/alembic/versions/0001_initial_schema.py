"""Initial schema and PostgreSQL Row-Level Security policies.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-08
"""

from alembic import op
from app.core.database import Base
import app.models  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

TENANT_TABLES = [
    "memberships",
    "student_profiles",
    "guardian_links",
    "courses",
    "enquiries",
    "enquiry_assignments",
    "follow_ups",
    "demo_classes",
    "admissions",
    "admin_appointments",
    "authorization_documents",
    "consent_records",
    "notifications",
]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
            op.execute(
                f"""
                CREATE POLICY tenant_isolation_{table} ON {table}
                USING (
                    current_setting('app.current_institute_id', true) IS NULL
                    OR current_setting('app.current_institute_id', true) = ''
                    OR institute_id = current_setting('app.current_institute_id', true)::uuid
                );
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")
    Base.metadata.drop_all(bind=bind)
