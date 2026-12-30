from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip
from app.core.database import get_db
from app.models.models import RegistrationMode, Student, VerificationStatus
from app.schemas.schemas import PublicRegistrationRequest, PublicRegistrationResponse
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/public", tags=["Public QR Registration"])


@router.get("/camp-info")
def get_public_camp_info(db: Session = Depends(get_db)) -> dict:
    camp = get_camp_settings(db)
    return {
        "school_name": camp.school_name,
        "camp_name": camp.camp_name,
        "camp_code": camp.camp_code,
        "public_registration_open": camp.public_registration_open,
    }


def check_duplicate_student(db: Session, payload: PublicRegistrationRequest) -> None:
    existing_by_id = (
        db.query(Student)
        .filter(func.lower(Student.student_id_code) == payload.student_id_code.lower())
        .first()
    )
    if existing_by_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A student with this Student ID is already registered.",
        )

    existing_by_identity = (
        db.query(Student)
        .filter(
            func.lower(Student.full_name) == payload.full_name.lower(),
            func.lower(Student.class_name) == payload.class_name.lower(),
            func.lower(Student.section) == payload.section.lower(),
            Student.guardian_whatsapp == payload.guardian_whatsapp,
        )
        .first()
    )
    if existing_by_identity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A matching student registration already exists for this class, section, and guardian WhatsApp.",
        )


@router.post("/register", response_model=PublicRegistrationResponse, status_code=status.HTTP_201_CREATED)
def public_qr_register(
    payload: PublicRegistrationRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> PublicRegistrationResponse:
    camp = get_camp_settings(db)
    if not camp.public_registration_open:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public QR self-registration is currently closed.",
        )

    if not payload.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Guardian consent is required to submit a health camp registration.",
        )

    check_duplicate_student(db, payload)

    student = Student(
        participant_type=payload.participant_type,
        student_id_code=payload.student_id_code,
        full_name=payload.full_name,
        age_years=payload.age_years,
        sex=payload.sex,
        class_name=payload.class_name,
        section=payload.section,
        guardian_name=payload.guardian_name,
        guardian_whatsapp=payload.guardian_whatsapp,
        whatsapp_verified=False,
        consent_given=True,
        consent_timestamp=datetime.now(timezone.utc),
        consent_withdrawn=False,
        registration_mode=RegistrationMode.QR_SELF,
        verification_status=VerificationStatus.PENDING,
    )
    db.add(student)
    db.flush()

    ref_code = f"PEND-{student.id:04d}"
    log_audit(
        db,
        action="PUBLIC_QR_REGISTRATION",
        target_type="student",
        target_id=str(student.id),
        details=f"Student ID {student.student_id_code} queued for staff verification",
        actor_username="qr_self_portal",
        actor_role="public",
        ip_address=get_client_ip(request),
    )
    db.commit()

    return PublicRegistrationResponse(
        status="queued",
        message=(
            "Registration submitted to the pending verification queue. "
            "School staff will verify your details and issue your official camp registration number."
        ),
        reference_code=ref_code,
        verification_status=VerificationStatus.PENDING,
    )
