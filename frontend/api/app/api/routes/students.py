from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip, get_current_user, require_roles
from app.api.routes.public import check_duplicate_student
from app.core.database import get_db
from app.models.models import (
    RegistrationMode,
    Student,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.schemas import (
    ConsentUpdateRequest,
    ManualRegistrationRequest,
    StudentOut,
    StudentVerifyRequest,
)
from app.services.audit_service import log_audit
from app.services.qr_service import generate_qr_token, render_qr_png

router = APIRouter(prefix="/api/students", tags=["Students & Registration"])

STAFF_REGISTRARS = [UserRole.ADMIN]
STAFF_VERIFIERS = [UserRole.ADMIN]


def _next_registration_number(db: Session, camp_code: str) -> str:
    approved_count = (
        db.query(Student)
        .filter(Student.registration_number.isnot(None))
        .count()
    )
    seq = approved_count + 1
    candidate = f"{camp_code}-{seq:04d}"
    while db.query(Student).filter(Student.registration_number == candidate).first():
        seq += 1
        candidate = f"{camp_code}-{seq:04d}"
    return candidate


def _to_student_out(student: Student) -> StudentOut:
    latest_screening = (
        sorted(student.screenings, key=lambda s: s.screened_at, reverse=True)[0]
        if student.screenings
        else None
    )
    latest_report = (
        sorted(student.reports, key=lambda r: r.generated_at, reverse=True)[0]
        if student.reports
        else None
    )
    return StudentOut(
        id=student.id,
        user_id=student.user_id,
        participant_type=student.participant_type,
        student_id_code=student.student_id_code,
        registration_number=student.registration_number,
        qr_token=student.qr_token,
        full_name=student.full_name,
        age_years=student.age_years,
        sex=student.sex,
        class_name=student.class_name,
        section=student.section,
        guardian_name=student.guardian_name,
        guardian_whatsapp=student.guardian_whatsapp,
        whatsapp_verified=student.whatsapp_verified,
        consent_given=student.consent_given,
        consent_timestamp=student.consent_timestamp,
        consent_withdrawn=student.consent_withdrawn,
        consent_notes=student.consent_notes,
        registration_mode=student.registration_mode,
        verification_status=student.verification_status,
        verified_at=student.verified_at,
        rejection_reason=student.rejection_reason,
        is_anonymized=student.is_anonymized,
        created_at=student.created_at,
        latest_screening_id=latest_screening.id if latest_screening else None,
        latest_review_status=latest_screening.review_status if latest_screening else None,
        latest_report_id=latest_report.id if latest_report else None,
    )


@router.get("", response_model=List[StudentOut])
def list_students(
    search: Optional[str] = Query(default=None),
    class_name: Optional[str] = Query(default=None),
    section: Optional[str] = Query(default=None),
    verification_status: Optional[VerificationStatus] = Query(default=None),
    registration_mode: Optional[RegistrationMode] = Query(default=None),
    screened: Optional[bool] = Query(default=None),
    consent_given: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[StudentOut]:
    query = db.query(Student)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.full_name.ilike(term),
                Student.student_id_code.ilike(term),
                Student.registration_number.ilike(term),
                Student.guardian_name.ilike(term),
            )
        )
    if class_name:
        query = query.filter(Student.class_name == class_name)
    if section:
        query = query.filter(Student.section == section)
    if verification_status:
        query = query.filter(Student.verification_status == verification_status)
    if registration_mode:
        query = query.filter(Student.registration_mode == registration_mode)
    if consent_given is not None:
        query = query.filter(Student.consent_given == consent_given)

    students = query.order_by(Student.created_at.desc()).all()
    if screened is True:
        students = [s for s in students if len(s.screenings) > 0]
    elif screened is False:
        students = [s for s in students if len(s.screenings) == 0]

    return [_to_student_out(s) for s in students]


@router.get("/lookup-by-qr/{qr_token}", response_model=StudentOut)
def lookup_by_qr(
    qr_token: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> StudentOut:
    student = db.query(Student).filter(Student.qr_token == qr_token).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student QR token not found")
    return _to_student_out(student)


@router.post("/manual", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def manual_register_student(
    payload: ManualRegistrationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(STAFF_REGISTRARS)),
) -> StudentOut:
    check_duplicate_student(db, payload)
    camp = get_camp_settings(db)

    # Volunteers can register; Teachers/Admins can auto-approve on creation
    can_auto_approve = payload.auto_approve and current_user.role in STAFF_VERIFIERS
    now = datetime.now(timezone.utc)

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
        whatsapp_verified=payload.whatsapp_verified if can_auto_approve else False,
        consent_given=payload.consent_given,
        consent_timestamp=now if payload.consent_given else None,
        consent_withdrawn=False,
        registration_mode=RegistrationMode.MANUAL,
        verification_status=VerificationStatus.APPROVED if can_auto_approve else VerificationStatus.PENDING,
        verified_by_id=current_user.id if can_auto_approve else None,
        verified_at=now if can_auto_approve else None,
        created_by_id=current_user.id,
        registration_number=_next_registration_number(db, camp.camp_code) if can_auto_approve else None,
        qr_token=generate_qr_token() if can_auto_approve else None,
    )
    db.add(student)
    db.flush()

    log_audit(
        db,
        action="MANUAL_REGISTRATION",
        target_type="student",
        target_id=str(student.id),
        details=f"Registered by {current_user.username} ({student.verification_status.value})",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _to_student_out(student)


@router.post("/{student_id}/verify", response_model=StudentOut)
def verify_student_registration(
    student_id: int,
    payload: StudentVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(STAFF_VERIFIERS)),
) -> StudentOut:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    camp = get_camp_settings(db)
    now = datetime.now(timezone.utc)

    if payload.approved:
        if not student.consent_given or student.consent_withdrawn:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot approve registration without active guardian consent.",
            )
        student.verification_status = VerificationStatus.APPROVED
        student.whatsapp_verified = payload.whatsapp_verified
        student.verified_by_id = current_user.id
        student.verified_at = now
        student.rejection_reason = None
        if not student.registration_number:
            student.registration_number = _next_registration_number(db, camp.camp_code)
        if not student.qr_token:
            student.qr_token = generate_qr_token()
        action = "REGISTRATION_APPROVED"
    else:
        student.verification_status = VerificationStatus.REJECTED
        student.verified_by_id = current_user.id
        student.verified_at = now
        student.rejection_reason = payload.rejection_reason or "Rejected during staff verification"
        action = "REGISTRATION_REJECTED"

    log_audit(
        db,
        action=action,
        target_type="student",
        target_id=str(student.id),
        details=f"RegNo: {student.registration_number or 'N/A'}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _to_student_out(student)


@router.patch("/{student_id}/consent", response_model=StudentOut)
def update_consent(
    student_id: int,
    payload: ConsentUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> StudentOut:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    student.consent_given = payload.consent_given
    student.consent_withdrawn = payload.consent_withdrawn
    student.consent_notes = payload.consent_notes
    if payload.consent_given and not payload.consent_withdrawn:
        student.consent_timestamp = datetime.now(timezone.utc)

    log_audit(
        db,
        action="CONSENT_UPDATED",
        target_type="student",
        target_id=str(student.id),
        details=f"consent_given={payload.consent_given}, withdrawn={payload.consent_withdrawn}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _to_student_out(student)


@router.get("/{student_id}/qr-code")
def get_student_qr_png(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Response:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student or student.verification_status != VerificationStatus.APPROVED or not student.qr_token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="QR badge is only available for approved students",
        )
    # Encode ONLY opaque token; never expose PII or medical records in QR code
    png_bytes = render_qr_png(f"HC-BADGE:{student.qr_token}")
    return Response(content=png_bytes, media_type="image/png")
