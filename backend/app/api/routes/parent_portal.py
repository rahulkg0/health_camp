import os
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip
from app.core.config import settings
from app.core.database import get_db
from app.core.security import mask_phone
from app.models.models import (
    HealthReport,
    OtpChallenge,
    ReportAccessEvent,
    ReportAccessToken,
    ReviewStatus,
    VerificationStatus,
)
from app.schemas.schemas import normalize_phone
from app.services.audit_service import log_audit
from app.services.otp_service import (
    OtpDeliveryError,
    OtpProviderNotConfiguredError,
    check_otp_provider_status,
    generate_otp_code,
    hash_otp,
    rate_limiter,
    send_otp,
    verify_otp_hash,
)
from app.services.pdf_service import generate_student_report_pdf
from app.services.report_token_service import (
    create_short_lived_download_token,
    verify_short_lived_download_token,
)

router = APIRouter(prefix="/api/parent-portal", tags=["Parent Health Report Portal"])


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _validate_active_report_token(db: Session, token_str: str) -> ReportAccessToken:
    rt = db.query(ReportAccessToken).filter(ReportAccessToken.token == token_str).first()
    if not rt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid report access link.")
    if rt.is_revoked:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This report access link has been revoked.")
    if ensure_utc(rt.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This report access link has expired.")

    student = rt.student
    if not student or student.verification_status != VerificationStatus.APPROVED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Student record is not approved.")
    if not student.consent_given or student.consent_withdrawn:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guardian consent is not active.")
    if rt.screening.review_status == ReviewStatus.PENDING_REVIEW:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Report is awaiting clinical review.")
    return rt


class OtpRequestPayload(BaseModel):
    token: str = Field(..., min_length=16, max_length=128)
    guardian_whatsapp: str = Field(..., min_length=10, max_length=24)


class OtpVerifyPayload(BaseModel):
    token: str = Field(..., min_length=16, max_length=128)
    guardian_whatsapp: str = Field(..., min_length=10, max_length=24)
    otp_code: str = Field(..., min_length=4, max_length=10)


class DirectVerifyPayload(BaseModel):
    token: str = Field(..., min_length=16, max_length=128)
    guardian_whatsapp: str = Field(..., min_length=10, max_length=24)
    student_id_code: str = Field(..., min_length=2, max_length=64)


@router.get("/info")
def get_portal_info(
    token: str = Query(..., min_length=16, max_length=128),
    db: Session = Depends(get_db),
) -> dict:
    """Minimal school-branded metadata for the QR scan page. Never exposes student PII or medical data."""
    rt = _validate_active_report_token(db, token)
    camp = get_camp_settings(db)
    configured, provider, reason = check_otp_provider_status()
    return {
        "valid": True,
        "school_name": camp.school_name,
        "camp_name": camp.camp_name,
        "expires_at": ensure_utc(rt.expires_at).isoformat(),
        "otp_provider_configured": configured,
        "otp_provider": provider,
        "otp_provider_message": reason,
    }


@router.post("/request-otp")
def request_parent_otp(
    payload: OtpRequestPayload,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    ip = get_client_ip(request)
    ua = (request.headers.get("User-Agent") or "")[:255]

    if not rate_limiter.check_and_record(f"otp_req:{ip}:{payload.token[:12]}", max_requests=5, window_seconds=600):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many OTP requests. Please wait 10 minutes before trying again.",
        )

    rt = _validate_active_report_token(db, payload.token)
    student = rt.student

    try:
        normalized = normalize_phone(payload.guardian_whatsapp)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if normalized != student.guardian_whatsapp:
        db.add(
            ReportAccessEvent(
                report_token_id=rt.id,
                student_id=student.id,
                event_type="phone_mismatch",
                ip_address=ip,
                user_agent=ua,
                details=f"Entered {mask_phone(normalized)} did not match registered guardian number",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The mobile number entered does not match the registered guardian number.",
        )

    configured, _, reason = check_otp_provider_status()
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=reason or "OTP delivery provider is not configured.",
        )

    otp_code = generate_otp_code()
    camp = get_camp_settings(db)

    try:
        provider_used = send_otp(student.guardian_whatsapp, otp_code, camp.school_name)
    except OtpProviderNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except OtpDeliveryError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    now = datetime.now(timezone.utc)
    challenge = OtpChallenge(
        report_token_id=rt.id,
        phone_masked=mask_phone(student.guardian_whatsapp),
        otp_hash=hash_otp(otp_code, student.guardian_whatsapp),
        expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        attempts=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
    )
    db.add(challenge)
    db.add(
        ReportAccessEvent(
            report_token_id=rt.id,
            student_id=student.id,
            event_type="otp_requested",
            ip_address=ip,
            user_agent=ua,
            details=f"OTP dispatched via {provider_used} to {mask_phone(student.guardian_whatsapp)}",
        )
    )
    log_audit(
        db,
        action="PARENT_OTP_REQUESTED",
        target_type="report_access_token",
        target_id=str(rt.id),
        details=f"Sent via {provider_used} to {mask_phone(student.guardian_whatsapp)}",
        actor_username="parent_portal",
        actor_role="guardian",
        ip_address=ip,
    )
    db.commit()

    return {
        "sent": True,
        "recipient_masked": mask_phone(student.guardian_whatsapp),
        "expires_in_seconds": settings.OTP_TTL_SECONDS,
    }


@router.post("/verify-otp")
def verify_parent_otp(
    payload: OtpVerifyPayload,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    ip = get_client_ip(request)
    ua = (request.headers.get("User-Agent") or "")[:255]

    if not rate_limiter.check_and_record(f"otp_ver:{ip}:{payload.token[:12]}", max_requests=10, window_seconds=600):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification attempts. Please wait 10 minutes.",
        )

    rt = _validate_active_report_token(db, payload.token)
    student = rt.student

    try:
        normalized = normalize_phone(payload.guardian_whatsapp)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if normalized != student.guardian_whatsapp:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid mobile number or OTP.")

    challenge = (
        db.query(OtpChallenge)
        .filter(
            OtpChallenge.report_token_id == rt.id,
            OtpChallenge.verified_at.is_(None),
        )
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )
    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active OTP challenge found. Request a new OTP.")

    now = datetime.now(timezone.utc)
    if ensure_utc(challenge.expires_at) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired. Please request a new one.")

    if challenge.attempts >= challenge.max_attempts:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Maximum OTP attempts exceeded.")

    if not verify_otp_hash(payload.otp_code.strip(), student.guardian_whatsapp, challenge.otp_hash):
        challenge.attempts += 1
        db.add(
            ReportAccessEvent(
                report_token_id=rt.id,
                student_id=student.id,
                event_type="otp_failed",
                ip_address=ip,
                user_agent=ua,
                details=f"Attempt {challenge.attempts}/{challenge.max_attempts}",
            )
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect OTP code.")

    challenge.verified_at = now
    rt.access_count += 1
    rt.last_accessed_at = now

    dl_token = create_short_lived_download_token(rt.id, student.id)

    db.add(
        ReportAccessEvent(
            report_token_id=rt.id,
            student_id=student.id,
            event_type="otp_verified",
            ip_address=ip,
            user_agent=ua,
            details="Guardian identity verified via OTP",
        )
    )
    log_audit(
        db,
        action="PARENT_OTP_VERIFIED",
        target_type="report_access_token",
        target_id=str(rt.id),
        details=f"Verified for student {student.registration_number}",
        actor_username="parent_portal",
        actor_role="guardian",
        ip_address=ip,
    )
    db.commit()

    return {
        "verified": True,
        "student_name": student.full_name,
        "class_name": student.class_name,
        "section": student.section,
        "screening_date": ensure_utc(rt.screening.screened_at).date().isoformat(),
        "download_token": dl_token,
        "download_expires_in_seconds": settings.DOWNLOAD_LINK_TTL_SECONDS,
    }


@router.post("/verify-direct")
def verify_parent_direct(
    payload: DirectVerifyPayload,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    """Verify using registered mobile number + School ID when no SMS OTP provider is configured."""
    configured, _, _ = check_otp_provider_status()
    if configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP provider is active; please verify via OTP.",
        )

    ip = get_client_ip(request)
    ua = (request.headers.get("User-Agent") or "")[:255]

    if not rate_limiter.check_and_record(f"direct_ver:{ip}:{payload.token[:12]}", max_requests=10, window_seconds=600):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification attempts. Please wait 10 minutes.",
        )

    rt = _validate_active_report_token(db, payload.token)
    student = rt.student

    try:
        normalized = normalize_phone(payload.guardian_whatsapp)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    phone_ok = normalized == student.guardian_whatsapp
    id_ok = payload.student_id_code.strip().lower() == student.student_id_code.lower()
    if not (phone_ok and id_ok):
        db.add(
            ReportAccessEvent(
                report_token_id=rt.id,
                student_id=student.id,
                event_type="direct_verify_failed",
                ip_address=ip,
                user_agent=ua,
                details="Mobile number or School ID did not match",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Mobile number or School ID does not match our records.",
        )

    now = datetime.now(timezone.utc)
    rt.access_count += 1
    rt.last_accessed_at = now
    dl_token = create_short_lived_download_token(rt.id, student.id)

    db.add(
        ReportAccessEvent(
            report_token_id=rt.id,
            student_id=student.id,
            event_type="direct_verified",
            ip_address=ip,
            user_agent=ua,
            details="Verified via mobile number + School ID (no OTP)",
        )
    )
    log_audit(
        db,
        action="PARENT_DIRECT_VERIFIED",
        target_type="report_access_token",
        target_id=str(rt.id),
        details=f"Verified for {student.registration_number}",
        actor_username="parent_portal",
        actor_role="guardian",
        ip_address=ip,
    )
    db.commit()

    return {
        "verified": True,
        "student_name": student.full_name,
        "class_name": student.class_name,
        "section": student.section,
        "screening_date": ensure_utc(rt.screening.screened_at).date().isoformat(),
        "download_token": dl_token,
        "download_expires_in_seconds": settings.DOWNLOAD_LINK_TTL_SECONDS,
    }


@router.get("/download")
def download_parent_report_pdf(
    dl_token: str = Query(..., min_length=20),
    request: Request = None,
    db: Session = Depends(get_db),
) -> FileResponse:
    payload = verify_short_lived_download_token(dl_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Download link is invalid or has expired. Please re-verify via OTP.",
        )

    rt = db.query(ReportAccessToken).filter(ReportAccessToken.id == payload["rtid"]).first()
    if not rt or rt.student_id != payload["sid"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report access record not found.")

    _validate_active_report_token(db, rt.token)

    student = rt.student
    screening = rt.screening
    report = rt.report

    if not report or not os.path.exists(report.file_path):
        camp = get_camp_settings(db)
        existing_count = db.query(HealthReport).count() + 1
        report_code = f"RPT-{camp.camp_code}-{student.id:04d}-{existing_count:03d}"
        file_path = generate_student_report_pdf(student, screening, camp, report_code)
        report = HealthReport(
            student_id=student.id,
            screening_id=screening.id,
            report_code=report_code,
            file_path=file_path,
        )
        db.add(report)
        db.flush()
        rt.report_id = report.id

    ip = get_client_ip(request) if request else "unknown"
    ua = (request.headers.get("User-Agent") or "")[:255] if request else ""
    db.add(
        ReportAccessEvent(
            report_token_id=rt.id,
            student_id=student.id,
            event_type="pdf_downloaded",
            ip_address=ip,
            user_agent=ua,
            details=f"Downloaded {report.report_code}.pdf via short-lived link",
        )
    )
    log_audit(
        db,
        action="PARENT_PDF_DOWNLOADED",
        target_type="health_report",
        target_id=str(report.id),
        details=f"Report {report.report_code} downloaded via Parent Portal",
        actor_username="parent_portal",
        actor_role="guardian",
        ip_address=ip,
    )
    db.commit()

    return FileResponse(
        path=report.file_path,
        media_type="application/pdf",
        filename=f"{report.report_code}.pdf",
    )
