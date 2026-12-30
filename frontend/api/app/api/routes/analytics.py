from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.models import (
    HealthReport,
    HealthScreening,
    MessageStatus,
    ReviewStatus,
    Student,
    User,
    UserRole,
    VerificationStatus,
    WhatsAppLog,
)
from app.schemas.schemas import DashboardAnalyticsOut

router = APIRouter(prefix="/api/analytics", tags=["Dashboard Analytics"])


@router.get("/overview", response_model=DashboardAnalyticsOut)
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> DashboardAnalyticsOut:
    total_registrations = db.query(Student).count()
    pending_verification = (
        db.query(Student).filter(Student.verification_status == VerificationStatus.PENDING).count()
    )
    verified_students = (
        db.query(Student).filter(Student.verification_status == VerificationStatus.APPROVED).count()
    )
    rejected_registrations = (
        db.query(Student).filter(Student.verification_status == VerificationStatus.REJECTED).count()
    )

    screened_student_ids = {
        row[0] for row in db.query(HealthScreening.student_id).distinct().all()
    }
    approved_student_ids = {
        row[0]
        for row in db.query(Student.id)
        .filter(Student.verification_status == VerificationStatus.APPROVED)
        .all()
    }
    screened_students = len(screened_student_ids & approved_student_ids)
    pending_screenings = max(0, len(approved_student_ids) - screened_students)

    reviewed_screenings = (
        db.query(HealthScreening)
        .filter(HealthScreening.review_status != ReviewStatus.PENDING_REVIEW)
        .count()
    )
    reports_generated = db.query(HealthReport).count()
    messages_sent = (
        db.query(WhatsAppLog)
        .filter(WhatsAppLog.status.in_([MessageStatus.SENT, MessageStatus.MANUAL_FALLBACK]))
        .count()
    )

    return DashboardAnalyticsOut(
        total_registrations=total_registrations,
        pending_verification=pending_verification,
        verified_students=verified_students,
        rejected_registrations=rejected_registrations,
        screened_students=screened_students,
        pending_screenings=pending_screenings,
        reviewed_screenings=reviewed_screenings,
        reports_generated=reports_generated,
        messages_sent=messages_sent,
    )
