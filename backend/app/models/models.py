import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class RegistrationMode(str, enum.Enum):
    QR_SELF = "qr_self"
    MANUAL = "manual"


class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Sex(str, enum.Enum):
    FEMALE = "female"
    MALE = "male"
    OTHER = "other"


class ReviewStatus(str, enum.Enum):
    PENDING_REVIEW = "pending_review"
    REVIEWED = "reviewed"
    FOLLOW_UP_RECOMMENDED = "follow_up_recommended"


class MessageStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"
    MANUAL_FALLBACK = "manual_fallback"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.STUDENT)
    qualification = Column(String(120), nullable=True)  # e.g., MBBS, MD Pediatrics, RN
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CampSettings(Base):
    __tablename__ = "camp_settings"

    id = Column(Integer, primary_key=True, index=True)
    school_name = Column(String(180), nullable=False, default="CM Shri Yamuna Vihar")
    camp_name = Column(String(180), nullable=False, default="Annual Student Health & Wellness Camp 2026")
    camp_code = Column(String(32), nullable=False, default="HC-2026")
    public_registration_open = Column(Boolean, default=True, nullable=False)
    retention_days = Column(Integer, default=365, nullable=False)
    medical_disclaimer = Column(
        Text,
        nullable=False,
        default=(
            "This informational screening summary is recorded as part of the student-organised school health camp "
            "activity under school supervision. It does not constitute a medical diagnosis. BMI and blood pressure "
            "for children must not be interpreted using adult thresholds; consult a qualified healthcare professional "
            "for age- and sex-specific evaluation."
        ),
    )
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("student_id_code", name="uq_student_id_code"),
        UniqueConstraint("registration_number", name="uq_registration_number"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, unique=True, index=True)
    participant_type = Column(String(16), default="student", nullable=False)  # student | teacher
    student_id_code = Column(String(64), nullable=False, index=True)  # School-issued ID
    registration_number = Column(String(32), nullable=True, index=True)  # Assigned only on approval
    qr_token = Column(String(64), unique=True, nullable=True, index=True)  # Opaque non-PII lookup token

    full_name = Column(String(140), nullable=False, index=True)
    age_years = Column(Integer, nullable=False)
    sex = Column(Enum(Sex), nullable=False)
    class_name = Column(String(32), nullable=False, index=True)
    section = Column(String(16), nullable=False, index=True)

    guardian_name = Column(String(140), nullable=False)
    guardian_whatsapp = Column(String(24), nullable=False, index=True)
    whatsapp_verified = Column(Boolean, default=False, nullable=False)

    consent_given = Column(Boolean, default=False, nullable=False)
    consent_timestamp = Column(DateTime(timezone=True), nullable=True)
    consent_withdrawn = Column(Boolean, default=False, nullable=False)
    consent_notes = Column(String(255), nullable=True)

    registration_mode = Column(Enum(RegistrationMode), nullable=False)
    verification_status = Column(
        Enum(VerificationStatus), default=VerificationStatus.PENDING, nullable=False, index=True
    )
    verified_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(String(255), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    is_anonymized = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    screenings = relationship("HealthScreening", back_populates="student", cascade="all, delete-orphan")
    reports = relationship("HealthReport", back_populates="student", cascade="all, delete-orphan")
    messages = relationship("WhatsAppLog", back_populates="student", cascade="all, delete-orphan")


class HealthScreening(Base):
    __tablename__ = "health_screenings"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)

    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    bmi = Column(Float, nullable=False)  # Calculated automatically; no adult diagnostic label
    systolic_bp = Column(Integer, nullable=False)
    diastolic_bp = Column(Integer, nullable=False)
    spo2_percent = Column(Float, nullable=False)
    temperature_c = Column(Float, nullable=False)

    measurement_operator_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    measurement_operator_name = Column(String(120), nullable=False)

    professional_reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    professional_reviewer_name = Column(String(120), nullable=True)
    reviewer_qualification = Column(String(120), nullable=True)

    review_status = Column(Enum(ReviewStatus), default=ReviewStatus.PENDING_REVIEW, nullable=False, index=True)
    clinical_notes = Column(Text, nullable=True)
    follow_up_recommended = Column(Boolean, default=False, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    screened_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="screenings")
    reports = relationship("HealthReport", back_populates="screening", cascade="all, delete-orphan")


class HealthReport(Base):
    __tablename__ = "health_reports"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    screening_id = Column(Integer, ForeignKey("health_screenings.id", ondelete="CASCADE"), nullable=False)
    report_code = Column(String(48), unique=True, nullable=False, index=True)
    file_path = Column(String(512), nullable=False)
    generated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    student = relationship("Student", back_populates="reports")
    screening = relationship("HealthScreening", back_populates="reports")


class WhatsAppLog(Base):
    __tablename__ = "whatsapp_logs"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    report_id = Column(Integer, ForeignKey("health_reports.id", ondelete="SET NULL"), nullable=True)
    recipient_masked = Column(String(32), nullable=False)
    delivery_mode = Column(String(32), nullable=False)  # cloud_api | manual_fallback
    status = Column(Enum(MessageStatus), nullable=False)
    provider_message_id = Column(String(128), nullable=True)
    error_detail = Column(Text, nullable=True)
    sent_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    sent_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    student = relationship("Student", back_populates="messages")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_username = Column(String(64), nullable=False)
    actor_role = Column(String(32), nullable=False)
    action = Column(String(64), nullable=False, index=True)
    target_type = Column(String(64), nullable=False)
    target_id = Column(String(64), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class ReportAccessToken(Base):
    __tablename__ = "report_access_tokens"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    screening_id = Column(Integer, ForeignKey("health_screenings.id", ondelete="CASCADE"), nullable=False)
    report_id = Column(Integer, ForeignKey("health_reports.id", ondelete="SET NULL"), nullable=True)
    token = Column(String(96), unique=True, nullable=False, index=True)
    is_revoked = Column(Boolean, default=False, nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoked_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    access_count = Column(Integer, default=0, nullable=False)
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    student = relationship("Student")
    screening = relationship("HealthScreening")
    report = relationship("HealthReport")


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"

    id = Column(Integer, primary_key=True, index=True)
    report_token_id = Column(Integer, ForeignKey("report_access_tokens.id", ondelete="CASCADE"), nullable=False, index=True)
    phone_masked = Column(String(32), nullable=False)
    otp_hash = Column(String(128), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=5, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReportAccessEvent(Base):
    __tablename__ = "report_access_events"

    id = Column(Integer, primary_key=True, index=True)
    report_token_id = Column(Integer, ForeignKey("report_access_tokens.id", ondelete="SET NULL"), nullable=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(48), nullable=False, index=True)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(255), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
