import os
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip, get_current_user
from app.api.routes.public import check_duplicate_student
from app.api.routes.students import _to_student_out
from app.core.database import get_db
from app.models.models import (
    HealthReport,
    HealthScreening,
    RegistrationMode,
    Student,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.schemas import PublicRegistrationRequest, ScreeningOut, StudentOut
from app.services.audit_service import log_audit
from app.services.pdf_service import generate_student_report_pdf

router = APIRouter(prefix="/api/my", tags=["Participant Self-Service (Teacher & Student)"])


def _get_own_participant(db: Session, user: User) -> Optional[Student]:
    return db.query(Student).filter(Student.user_id == user.id).first()


@router.get("/profile", response_model=Optional[StudentOut])
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Optional[StudentOut]:
    participant = _get_own_participant(db, current_user)
    if not participant:
        return None
    return _to_student_out(participant)


@router.post("/register", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def register_my_profile(
    payload: PublicRegistrationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentOut:
    if _get_own_participant(db, current_user):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Your account already has a health camp registration.",
        )
    if not payload.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent is required to submit a health camp registration.",
        )

    check_duplicate_student(db, payload)
    ptype = "teacher" if current_user.role == UserRole.TEACHER else payload.participant_type

    participant = Student(
        user_id=current_user.id,
        participant_type=ptype,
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
        created_by_id=current_user.id,
    )
    db.add(participant)
    db.flush()

    log_audit(
        db,
        action="PARTICIPANT_SELF_REGISTRATION",
        target_type="student",
        target_id=str(participant.id),
        details=f"User {current_user.username} ({current_user.role.value}) registered for camp",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(participant)
    return _to_student_out(participant)


@router.get("/screening", response_model=List[ScreeningOut])
def get_my_screenings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ScreeningOut]:
    participant = _get_own_participant(db, current_user)
    if not participant:
        return []
    screenings = (
        db.query(HealthScreening)
        .filter(HealthScreening.student_id == participant.id)
        .order_by(HealthScreening.screened_at.desc())
        .all()
    )
    return [ScreeningOut.model_validate(s) for s in screenings]


@router.get("/report/download")
def download_my_report(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    participant = _get_own_participant(db, current_user)
    if not participant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No camp registration found for your account.")
    if participant.verification_status != VerificationStatus.APPROVED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your registration is pending verification.")
    if not participant.consent_given or participant.consent_withdrawn:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Active consent is required.")

    screening = (
        db.query(HealthScreening)
        .filter(HealthScreening.student_id == participant.id)
        .order_by(HealthScreening.screened_at.desc())
        .first()
    )
    if not screening:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No screening measurements recorded yet.")

    report = (
        db.query(HealthReport)
        .filter(HealthReport.screening_id == screening.id)
        .order_by(HealthReport.generated_at.desc())
        .first()
    )
    if not report or not os.path.exists(report.file_path):
        camp = get_camp_settings(db)
        existing_count = db.query(HealthReport).count() + 1
        report_code = f"RPT-{camp.camp_code}-{participant.id:04d}-{existing_count:03d}"
        file_path = generate_student_report_pdf(participant, screening, camp, report_code)
        report = HealthReport(
            student_id=participant.id,
            screening_id=screening.id,
            report_code=report_code,
            file_path=file_path,
            generated_by_id=current_user.id,
        )
        db.add(report)
        db.flush()

    log_audit(
        db,
        action="PARTICIPANT_OWN_PDF_DOWNLOADED",
        target_type="health_report",
        target_id=str(report.id),
        details=f"Downloaded own report {report.report_code}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()

    return FileResponse(
        path=report.file_path,
        media_type="application/pdf",
        filename=f"{report.report_code}.pdf",
    )
