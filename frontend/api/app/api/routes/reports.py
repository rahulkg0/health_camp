import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip, get_current_user, require_roles
from app.core.database import get_db
from app.models.models import (
    HealthReport,
    HealthScreening,
    ReportAccessToken,
    ReviewStatus,
    Student,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.schemas import ClassSummaryRow, ReportOut
from app.services.audit_service import log_audit
from app.services.export_service import export_students_csv, export_students_xlsx
from app.services.pdf_service import generate_student_report_pdf

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


@router.post("/generate/{screening_id}", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    screening_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> ReportOut:
    screening = db.query(HealthScreening).filter(HealthScreening.id == screening_id).first()
    if not screening:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening record not found")

    student = screening.student
    if student.verification_status != VerificationStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot generate report for an unverified participant.",
        )

    camp = get_camp_settings(db)
    existing_count = db.query(HealthReport).count() + 1
    report_code = f"RPT-{camp.camp_code}-{student.id:04d}-{existing_count:03d}"
    file_path = generate_student_report_pdf(student, screening, camp, report_code)

    report = HealthReport(
        student_id=student.id,
        screening_id=screening.id,
        report_code=report_code,
        file_path=file_path,
        generated_by_id=current_user.id,
    )
    db.add(report)
    db.flush()

    active_tokens = (
        db.query(ReportAccessToken)
        .filter(
            ReportAccessToken.screening_id == screening.id,
            ReportAccessToken.is_revoked == False,  # noqa: E712
        )
        .all()
    )
    for tok in active_tokens:
        tok.report_id = report.id

    log_audit(
        db,
        action="PDF_REPORT_GENERATED",
        target_type="health_report",
        target_id=str(report.id),
        details=f"Report {report_code} for {student.registration_number}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(report)
    return ReportOut.model_validate(report)


@router.get("/{report_id}/download")
def download_report_pdf(
    report_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> FileResponse:
    report = db.query(HealthReport).filter(HealthReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report PDF not found")

    if not os.path.exists(report.file_path):
        camp = get_camp_settings(db)
        report.file_path = generate_student_report_pdf(
            report.student,
            report.screening,
            camp,
            report.report_code,
        )

    log_audit(
        db,
        action="PDF_REPORT_DOWNLOADED",
        target_type="health_report",
        target_id=str(report.id),
        details=f"Report {report.report_code}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return FileResponse(
        path=report.file_path,
        media_type="application/pdf",
        filename=f"{report.report_code}.pdf",
    )


@router.get("/class-summary", response_model=List[ClassSummaryRow])
def class_wise_summary(
    class_name: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[ClassSummaryRow]:
    query = db.query(Student).filter(Student.verification_status == VerificationStatus.APPROVED)
    if class_name:
        query = query.filter(Student.class_name == class_name)

    students = query.all()
    buckets: dict[tuple[str, str], ClassSummaryRow] = {}

    for s in students:
        key = (s.class_name, s.section)
        if key not in buckets:
            buckets[key] = ClassSummaryRow(
                class_name=s.class_name,
                section=s.section,
                total_verified=0,
                screened_count=0,
                pending_screening_count=0,
                reviewed_count=0,
                follow_up_count=0,
                reports_count=0,
            )
        row = buckets[key]
        row.total_verified += 1
        if s.screenings:
            row.screened_count += 1
            latest = sorted(s.screenings, key=lambda sc: sc.screened_at, reverse=True)[0]
            if latest.review_status != ReviewStatus.PENDING_REVIEW:
                row.reviewed_count += 1
            if latest.follow_up_recommended:
                row.follow_up_count += 1
        else:
            row.pending_screening_count += 1
        if s.reports:
            row.reports_count += 1

    return sorted(buckets.values(), key=lambda r: (r.class_name, r.section))


@router.get("/export/csv")
def export_csv(
    request: Request,
    class_name: Optional[str] = Query(default=None),
    verification_status: Optional[VerificationStatus] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Response:
    query = db.query(Student)
    if class_name:
        query = query.filter(Student.class_name == class_name)
    if verification_status:
        query = query.filter(Student.verification_status == verification_status)
    students = query.order_by(Student.class_name, Student.section, Student.full_name).all()

    csv_bytes = export_students_csv(students)
    log_audit(
        db,
        action="EXPORT_CSV",
        target_type="students",
        details=f"Exported {len(students)} rows",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="health_camp_records.csv"'},
    )


@router.get("/export/excel")
def export_excel(
    request: Request,
    class_name: Optional[str] = Query(default=None),
    verification_status: Optional[VerificationStatus] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Response:
    query = db.query(Student)
    if class_name:
        query = query.filter(Student.class_name == class_name)
    if verification_status:
        query = query.filter(Student.verification_status == verification_status)
    students = query.order_by(Student.class_name, Student.section, Student.full_name).all()

    xlsx_bytes = export_students_xlsx(students)
    log_audit(
        db,
        action="EXPORT_EXCEL",
        target_type="students",
        details=f"Exported {len(students)} rows",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="health_camp_records.xlsx"'},
    )
