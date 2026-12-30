from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip, get_current_user, require_roles
from app.core.database import get_db
from app.core.security import mask_phone
from app.models.models import (
    HealthReport,
    MessageStatus,
    Student,
    User,
    UserRole,
    VerificationStatus,
    WhatsAppLog,
)
from app.schemas.schemas import WhatsAppLogOut, WhatsAppSendRequest
from app.services.audit_service import log_audit
from app.services.whatsapp_service import build_manual_whatsapp_url, send_pdf_via_whatsapp_cloud_api

router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp Dispatch"])


@router.post("/send", response_model=WhatsAppLogOut)
def send_report_whatsapp(
    payload: WhatsAppSendRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> WhatsAppLogOut:
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    if student.verification_status != VerificationStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="WhatsApp delivery is blocked until student registration is staff-approved.",
        )

    if not student.consent_given or student.consent_withdrawn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="WhatsApp delivery is blocked without active guardian consent.",
        )

    if not student.whatsapp_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Guardian WhatsApp number must be verified by staff before sending reports.",
        )

    report = None
    if payload.report_id:
        report = db.query(HealthReport).filter(
            HealthReport.id == payload.report_id,
            HealthReport.student_id == student.id,
        ).first()
    elif student.reports:
        report = sorted(student.reports, key=lambda r: r.generated_at, reverse=True)[0]

    if not report:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Generate a PDF health report before dispatching via WhatsApp.",
        )

    camp = get_camp_settings(db)
    masked = mask_phone(student.guardian_whatsapp)
    manual_url = build_manual_whatsapp_url(student, camp, report)

    if payload.mode == "manual_fallback":
        log_entry = WhatsAppLog(
            student_id=student.id,
            report_id=report.id,
            recipient_masked=masked,
            delivery_mode="manual_fallback",
            status=MessageStatus.MANUAL_FALLBACK,
            sent_by_id=current_user.id,
        )
        db.add(log_entry)
        log_audit(
            db,
            action="WHATSAPP_MANUAL_FALLBACK",
            target_type="whatsapp_log",
            target_id=str(student.id),
            details=f"Report {report.report_code} manual share link prepared",
            actor=current_user,
            ip_address=get_client_ip(request),
        )
        db.commit()
        db.refresh(log_entry)
        out = WhatsAppLogOut.model_validate(log_entry)
        out.manual_share_url = manual_url
        return out

    ok, msg_id, err = send_pdf_via_whatsapp_cloud_api(student, report, camp)
    log_entry = WhatsAppLog(
        student_id=student.id,
        report_id=report.id,
        recipient_masked=masked,
        delivery_mode="cloud_api",
        status=MessageStatus.SENT if ok else MessageStatus.FAILED,
        provider_message_id=msg_id,
        error_detail=err,
        sent_by_id=current_user.id,
    )
    db.add(log_entry)
    log_audit(
        db,
        action="WHATSAPP_CLOUD_SEND" if ok else "WHATSAPP_CLOUD_FAILED",
        target_type="whatsapp_log",
        target_id=str(student.id),
        details=err or f"Message ID {msg_id}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(log_entry)
    out = WhatsAppLogOut.model_validate(log_entry)
    if not ok:
        out.manual_share_url = manual_url
    return out


@router.get("/logs", response_model=List[WhatsAppLogOut])
def list_whatsapp_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[WhatsAppLogOut]:
    logs = db.query(WhatsAppLog).order_by(WhatsAppLog.sent_at.desc()).limit(200).all()
    return [WhatsAppLogOut.model_validate(l) for l in logs]
