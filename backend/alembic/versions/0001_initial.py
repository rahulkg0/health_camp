"""Initial schema for School Health Camp Management System

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-19 13:25:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=64), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("admin", "teacher", "volunteer", "healthcare_pro", name="userrole"),
            nullable=False,
        ),
        sa.Column("qualification", sa.String(length=120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "camp_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("school_name", sa.String(length=180), nullable=False),
        sa.Column("camp_name", sa.String(length=180), nullable=False),
        sa.Column("camp_code", sa.String(length=32), nullable=False),
        sa.Column("public_registration_open", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("retention_days", sa.Integer(), nullable=False, server_default=sa.text("365")),
        sa.Column("medical_disclaimer", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id_code", sa.String(length=64), nullable=False),
        sa.Column("registration_number", sa.String(length=32), nullable=True),
        sa.Column("qr_token", sa.String(length=64), nullable=True, unique=True),
        sa.Column("full_name", sa.String(length=140), nullable=False),
        sa.Column("age_years", sa.Integer(), nullable=False),
        sa.Column("sex", sa.Enum("female", "male", "other", name="sex"), nullable=False),
        sa.Column("class_name", sa.String(length=32), nullable=False),
        sa.Column("section", sa.String(length=16), nullable=False),
        sa.Column("guardian_name", sa.String(length=140), nullable=False),
        sa.Column("guardian_whatsapp", sa.String(length=24), nullable=False),
        sa.Column("whatsapp_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("consent_given", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("consent_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("consent_withdrawn", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("consent_notes", sa.String(length=255), nullable=True),
        sa.Column("registration_mode", sa.Enum("qr_self", "manual", name="registrationmode"), nullable=False),
        sa.Column(
            "verification_status",
            sa.Enum("pending", "approved", "rejected", name="verificationstatus"),
            nullable=False,
        ),
        sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.String(length=255), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("is_anonymized", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id_code", name="uq_student_id_code"),
        sa.UniqueConstraint("registration_number", name="uq_registration_number"),
    )
    op.create_index("ix_students_student_id_code", "students", ["student_id_code"])
    op.create_index("ix_students_verification_status", "students", ["verification_status"])

    op.create_table(
        "health_screenings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("bmi", sa.Float(), nullable=False),
        sa.Column("systolic_bp", sa.Integer(), nullable=False),
        sa.Column("diastolic_bp", sa.Integer(), nullable=False),
        sa.Column("spo2_percent", sa.Float(), nullable=False),
        sa.Column("temperature_c", sa.Float(), nullable=False),
        sa.Column("measurement_operator_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("measurement_operator_name", sa.String(length=120), nullable=False),
        sa.Column("professional_reviewer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("professional_reviewer_name", sa.String(length=120), nullable=True),
        sa.Column("reviewer_qualification", sa.String(length=120), nullable=True),
        sa.Column(
            "review_status",
            sa.Enum("pending_review", "reviewed", "follow_up_recommended", name="reviewstatus"),
            nullable=False,
        ),
        sa.Column("clinical_notes", sa.Text(), nullable=True),
        sa.Column("follow_up_recommended", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("screened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "health_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "screening_id",
            sa.Integer(),
            sa.ForeignKey("health_screenings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("report_code", sa.String(length=48), nullable=False, unique=True),
        sa.Column("file_path", sa.String(length=512), nullable=False),
        sa.Column("generated_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "whatsapp_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("health_reports.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recipient_masked", sa.String(length=32), nullable=False),
        sa.Column("delivery_mode", sa.String(length=32), nullable=False),
        sa.Column("status", sa.Enum("sent", "failed", "manual_fallback", name="messagestatus"), nullable=False),
        sa.Column("provider_message_id", sa.String(length=128), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("sent_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_username", sa.String(length=64), nullable=False),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("whatsapp_logs")
    op.drop_table("health_reports")
    op.drop_table("health_screenings")
    op.drop_table("students")
    op.drop_table("camp_settings")
    op.drop_table("users")
