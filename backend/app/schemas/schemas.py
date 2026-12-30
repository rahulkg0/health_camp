import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.models import (
    MessageStatus,
    RegistrationMode,
    ReviewStatus,
    Sex,
    UserRole,
    VerificationStatus,
)


def normalize_phone(v: str) -> str:
    cleaned = re.sub(r"[^\d+]", "", v.strip())
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 10 or len(digits) > 15:
        raise ValueError("WhatsApp number must contain between 10 and 15 digits")
    if not cleaned.startswith("+"):
        return f"+{digits}"
    return cleaned


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole
    qualification: Optional[str] = Field(default=None, max_length=120)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[UserRole] = None
    qualification: Optional[str] = Field(default=None, max_length=120)
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    email: str
    role: UserRole
    qualification: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PublicRegistrationRequest(BaseModel):
    student_id_code: str = Field(..., min_length=2, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=140)
    age_years: int = Field(..., ge=3, le=100)
    sex: Sex
    participant_type: str = Field(default="student", pattern="^(student|teacher)$")
    class_name: str = Field(..., min_length=1, max_length=32)
    section: str = Field(..., min_length=1, max_length=16)
    guardian_name: str = Field(..., min_length=2, max_length=140)
    guardian_whatsapp: str = Field(..., min_length=10, max_length=24)
    consent_given: bool

    @field_validator("guardian_whatsapp")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("student_id_code", "full_name", "class_name", "section", "guardian_name")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class ManualRegistrationRequest(PublicRegistrationRequest):
    whatsapp_verified: bool = True
    auto_approve: bool = True


class PublicRegistrationResponse(BaseModel):
    status: str
    message: str
    reference_code: str
    verification_status: VerificationStatus


class StudentVerifyRequest(BaseModel):
    approved: bool
    whatsapp_verified: bool = True
    rejection_reason: Optional[str] = Field(default=None, max_length=255)


class ConsentUpdateRequest(BaseModel):
    consent_given: bool
    consent_withdrawn: bool = False
    consent_notes: Optional[str] = Field(default=None, max_length=255)


class StudentOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    participant_type: str = "student"
    student_id_code: str
    registration_number: Optional[str] = None
    qr_token: Optional[str] = None
    full_name: str
    age_years: int
    sex: Sex
    class_name: str
    section: str
    guardian_name: str
    guardian_whatsapp: str
    whatsapp_verified: bool
    consent_given: bool
    consent_timestamp: Optional[datetime] = None
    consent_withdrawn: bool
    consent_notes: Optional[str] = None
    registration_mode: RegistrationMode
    verification_status: VerificationStatus
    verified_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    is_anonymized: bool
    created_at: datetime
    latest_screening_id: Optional[int] = None
    latest_review_status: Optional[ReviewStatus] = None
    latest_report_id: Optional[int] = None

    model_config = {"from_attributes": True}


class ScreeningCreate(BaseModel):
    student_id: int
    height_cm: float = Field(..., ge=60.0, le=230.0)
    weight_kg: float = Field(..., ge=10.0, le=200.0)
    systolic_bp: int = Field(..., ge=50, le=240)
    diastolic_bp: int = Field(..., ge=30, le=150)
    spo2_percent: float = Field(..., ge=50.0, le=100.0)
    temperature_c: float = Field(..., ge=32.0, le=43.0)
    measurement_operator_name: Optional[str] = Field(default=None, max_length=120)
    clinical_notes: Optional[str] = Field(default=None, max_length=2000)


class ClinicalReviewRequest(BaseModel):
    review_status: ReviewStatus
    clinical_notes: Optional[str] = Field(default=None, max_length=2000)
    follow_up_recommended: bool = False


class ScreeningOut(BaseModel):
    id: int
    student_id: int
    height_cm: float
    weight_kg: float
    bmi: float
    systolic_bp: int
    diastolic_bp: int
    spo2_percent: float
    temperature_c: float
    measurement_operator_name: str
    professional_reviewer_id: Optional[int] = None
    professional_reviewer_name: Optional[str] = None
    reviewer_qualification: Optional[str] = None
    review_status: ReviewStatus
    clinical_notes: Optional[str] = None
    follow_up_recommended: bool
    reviewed_at: Optional[datetime] = None
    screened_at: datetime

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    id: int
    student_id: int
    screening_id: int
    report_code: str
    generated_at: datetime

    model_config = {"from_attributes": True}


class WhatsAppSendRequest(BaseModel):
    student_id: int
    report_id: Optional[int] = None
    mode: str = Field(default="cloud_api", pattern="^(cloud_api|manual_fallback)$")


class WhatsAppLogOut(BaseModel):
    id: int
    student_id: int
    report_id: Optional[int] = None
    recipient_masked: str
    delivery_mode: str
    status: MessageStatus
    provider_message_id: Optional[str] = None
    error_detail: Optional[str] = None
    sent_at: datetime
    manual_share_url: Optional[str] = None

    model_config = {"from_attributes": True}


class DashboardAnalyticsOut(BaseModel):
    total_registrations: int
    pending_verification: int
    verified_students: int
    rejected_registrations: int
    screened_students: int
    pending_screenings: int
    reviewed_screenings: int
    reports_generated: int
    messages_sent: int


class ClassSummaryRow(BaseModel):
    class_name: str
    section: str
    total_verified: int
    screened_count: int
    pending_screening_count: int
    reviewed_count: int
    follow_up_count: int
    reports_count: int


class CampSettingsOut(BaseModel):
    id: int
    school_name: str
    camp_name: str
    camp_code: str
    public_registration_open: bool
    retention_days: int
    medical_disclaimer: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class CampSettingsUpdate(BaseModel):
    school_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    camp_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    public_registration_open: Optional[bool] = None
    retention_days: Optional[int] = Field(default=None, ge=1, le=3650)
    medical_disclaimer: Optional[str] = Field(default=None, min_length=10, max_length=2000)


class AuditLogOut(BaseModel):
    id: int
    actor_username: str
    actor_role: str
    action: str
    target_type: str
    target_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BackupInfoOut(BaseModel):
    filename: str
    created_at: str
    size_bytes: int
    encrypted: bool = True


class RetentionRunOut(BaseModel):
    anonymized_count: int
    retention_days: int
    cutoff_date: str
