from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.models import (
    CampSettings,
    HealthScreening,
    RegistrationMode,
    ReviewStatus,
    Sex,
    Student,
    User,
    UserRole,
    VerificationStatus,
)
from app.services.qr_service import generate_qr_token
from app.services.report_token_service import issue_report_access_token


def seed_initial_data(db: Session) -> None:
    if not db.query(CampSettings).first():
        db.add(
            CampSettings(
                school_name=settings.SCHOOL_NAME,
                camp_name=settings.CAMP_NAME,
                camp_code=settings.CAMP_CODE,
                public_registration_open=True,
                retention_days=settings.DEFAULT_RETENTION_DAYS,
            )
        )

    demo_users = [
        ("admin", "Student Organiser (Camp Admin)", "admin@schoolcamp.local", "Admin@2026!", UserRole.ADMIN, "Student Organiser"),
        ("teacher1", "Ms. Priya Sharma", "teacher1@schoolcamp.local", "Teacher@2026!", UserRole.TEACHER, "Faculty Participant"),
        ("student1", "Demo Student Alpha", "student1@schoolcamp.local", "Student@2026!", UserRole.STUDENT, "Class 6-A"),
    ]

    user_map = {}
    for username, full_name, email, pw, role, qual in demo_users:
        existing = db.query(User).filter(User.username == username).first()
        if not existing:
            existing = User(
                username=username,
                full_name=full_name,
                email=email,
                hashed_password=get_password_hash(pw),
                role=role,
                qualification=qual,
            )
            db.add(existing)
            db.flush()
        user_map[username] = existing

    # Synthetic non-real demo participant records (only if empty)
    if db.query(Student).count() == 0:
        now = datetime.now(timezone.utc)
        stu_alpha = Student(
            user_id=user_map["student1"].id,
            participant_type="student",
            student_id_code="DEMO-STU-001",
            registration_number=f"{settings.CAMP_CODE}-0001",
            qr_token=generate_qr_token(),
            full_name="Demo Student Alpha",
            age_years=11,
            sex=Sex.FEMALE,
            class_name="6",
            section="A",
            guardian_name="Demo Guardian Alpha",
            guardian_whatsapp="+919000000001",
            whatsapp_verified=True,
            consent_given=True,
            consent_timestamp=now,
            registration_mode=RegistrationMode.MANUAL,
            verification_status=VerificationStatus.APPROVED,
            verified_at=now,
        )
        stu_beta = Student(
            participant_type="student",
            student_id_code="DEMO-STU-002",
            registration_number=None,
            qr_token=None,
            full_name="Demo Student Beta",
            age_years=13,
            sex=Sex.MALE,
            class_name="8",
            section="B",
            guardian_name="Demo Guardian Beta",
            guardian_whatsapp="+919000000002",
            whatsapp_verified=False,
            consent_given=True,
            consent_timestamp=now,
            registration_mode=RegistrationMode.QR_SELF,
            verification_status=VerificationStatus.PENDING,
        )
        teacher_part = Student(
            user_id=user_map["teacher1"].id,
            participant_type="teacher",
            student_id_code="DEMO-TCH-001",
            registration_number=f"{settings.CAMP_CODE}-0002",
            qr_token=generate_qr_token(),
            full_name="Ms. Priya Sharma",
            age_years=34,
            sex=Sex.FEMALE,
            class_name="Faculty",
            section="Staff",
            guardian_name="Ms. Priya Sharma",
            guardian_whatsapp="+919000000003",
            whatsapp_verified=True,
            consent_given=True,
            consent_timestamp=now,
            registration_mode=RegistrationMode.MANUAL,
            verification_status=VerificationStatus.APPROVED,
            verified_at=now,
        )
        db.add_all([stu_alpha, stu_beta, teacher_part])
        db.flush()

        # Seed one sample screening + report token for Demo Student Alpha
        sample_sc = HealthScreening(
            student_id=stu_alpha.id,
            height_cm=144.0,
            weight_kg=36.5,
            bmi=17.6,
            systolic_bp=102,
            diastolic_bp=66,
            spo2_percent=99.0,
            temperature_c=36.7,
            measurement_operator_id=user_map["admin"].id,
            measurement_operator_name=user_map["admin"].full_name,
            review_status=ReviewStatus.REVIEWED,
            clinical_notes="Recorded during annual camp activity.",
        )
        db.add(sample_sc)
        db.flush()
        issue_report_access_token(db, student=stu_alpha, screening=sample_sc, actor=user_map["admin"])

    db.commit()
