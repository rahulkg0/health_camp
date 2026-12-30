import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, decode_access_token
from app.models.models import HealthReport, HealthScreening, ReportAccessToken, Student, User


def build_report_access_url(token: str) -> str:
    base = settings.FRONTEND_URL.rstrip("/")
    return f"{base}/parent-report?token={token}"


def issue_report_access_token(
    db: Session,
    student: Student,
    screening: HealthScreening,
    report: Optional[HealthReport] = None,
    actor: Optional[User] = None,
    revoke_existing: bool = True,
) -> ReportAccessToken:
    now = datetime.now(timezone.utc)
    if revoke_existing:
        existing_tokens = (
            db.query(ReportAccessToken)
            .filter(
                ReportAccessToken.student_id == student.id,
                ReportAccessToken.is_revoked == False,  # noqa: E712
            )
            .all()
        )
        for tok in existing_tokens:
            tok.is_revoked = True
            tok.revoked_at = now
            tok.revoked_by_id = actor.id if actor else None

    token_str = secrets.token_urlsafe(32)
    record = ReportAccessToken(
        student_id=student.id,
        screening_id=screening.id,
        report_id=report.id if report else None,
        token=token_str,
        is_revoked=False,
        expires_at=now + timedelta(days=settings.REPORT_TOKEN_TTL_DAYS),
        created_by_id=actor.id if actor else None,
    )
    db.add(record)
    db.flush()
    return record


def create_short_lived_download_token(report_token_id: int, student_id: int) -> str:
    return create_access_token(
        {
            "scope": "parent_pdf_download",
            "rtid": report_token_id,
            "sid": student_id,
        },
        expires_delta=timedelta(seconds=settings.DOWNLOAD_LINK_TTL_SECONDS),
    )


def verify_short_lived_download_token(dl_token: str) -> Optional[Dict[str, Any]]:
    payload = decode_access_token(dl_token)
    if not payload or payload.get("scope") != "parent_pdf_download":
        return None
    if "rtid" not in payload or "sid" not in payload:
        return None
    return payload
