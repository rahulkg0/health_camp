from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.models.models import (
    HealthScreening,
    ReportAccessEvent,
    ReviewStatus,
    Student,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.schemas import ScreeningCreate, ScreeningOut
from app.services.audit_service import log_audit
from app.services.report_token_service import issue_report_access_token

router = APIRouter(prefix="/api/screenings", tags=["Health Camp Screenings"])


def compute_bmi(height_cm: float, weight_kg: float) -> float:
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 2)


@router.get("/student/{student_id}", response_model=List[ScreeningOut])
def list_student_screenings(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[ScreeningOut]:
    screenings = (
        db.query(HealthScreening)
        .filter(HealthScreening.student_id == student_id)
        .order_by(HealthScreening.screened_at.desc())
        .all()
    )
    return [ScreeningOut.model_validate(s) for s in screenings]


@router.post("", response_model=ScreeningOut, status_code=status.HTTP_201_CREATED)
def create_screening(
    payload: ScreeningCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> ScreeningOut:
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant not found")

    if student.verification_status != VerificationStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Participant registration must be verified and approved before recording measurements.",
        )

    if not student.consent_given or student.consent_withdrawn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Active consent is required before recording measurements.",
        )

    bmi_val = compute_bmi(payload.height_cm, payload.weight_kg)
    operator_name = (payload.measurement_operator_name or current_user.full_name).strip()

    screening = HealthScreening(
        student_id=student.id,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        bmi=bmi_val,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        spo2_percent=payload.spo2_percent,
        temperature_c=payload.temperature_c,
        measurement_operator_id=current_user.id,
        measurement_operator_name=operator_name,
        review_status=ReviewStatus.REVIEWED,
        clinical_notes=payload.clinical_notes,
    )
    db.add(screening)
    db.flush()

    rt = issue_report_access_token(
        db,
        student=student,
        screening=screening,
        report=None,
        actor=current_user,
        revoke_existing=True,
    )
    db.add(
        ReportAccessEvent(
            report_token_id=rt.id,
            student_id=student.id,
            event_type="token_issued",
            ip_address=get_client_ip(request),
            details=f"Issued on screening entry by {current_user.username}",
        )
    )

    log_audit(
        db,
        action="SCREENING_RECORDED",
        target_type="health_screening",
        target_id=str(screening.id),
        details=f"Participant {student.registration_number}; BMI={bmi_val} (informational)",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(screening)
    return ScreeningOut.model_validate(screening)
