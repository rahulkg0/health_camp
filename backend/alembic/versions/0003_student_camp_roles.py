"""Student-organised camp roles (admin, teacher, student) and participant linking

Revision ID: 0003_student_camp_roles
Revises: 0002_qr_report_access
Create Date: 2026-12-19 14:20:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_student_camp_roles"
down_revision: Union[str, None] = "0002_qr_report_access"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("students", sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))
    op.add_column(
        "students",
        sa.Column("participant_type", sa.String(length=16), nullable=False, server_default="student"),
    )
    op.create_unique_constraint("uq_students_user_id", "students", ["user_id"])

    op.execute(
        "UPDATE camp_settings SET school_name = 'CM Shri Yamuna Vihar' "
        "WHERE school_name = 'Greenfield Public School'"
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE users ALTER COLUMN role TYPE VARCHAR(32)")
        op.execute("UPDATE users SET role = 'admin' WHERE role = 'volunteer'")
        op.execute("UPDATE users SET role = 'teacher' WHERE role = 'healthcare_pro'")
        op.execute("DROP TYPE IF EXISTS userrole")
        op.execute("CREATE TYPE userrole AS ENUM ('admin', 'teacher', 'student')")
        op.execute("ALTER TABLE users ALTER COLUMN role TYPE userrole USING role::userrole")


def downgrade() -> None:
    op.drop_constraint("uq_students_user_id", "students", type_="unique")
    op.drop_column("students", "participant_type")
    op.drop_column("students", "user_id")
