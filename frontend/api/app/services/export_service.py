import csv
import io
from typing import List
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.models.models import HealthScreening, Student


EXPORT_HEADERS = [
    "Registration Number",
    "Student ID",
    "Full Name",
    "Age (Years)",
    "Sex",
    "Class",
    "Section",
    "Guardian Name",
    "Guardian WhatsApp",
    "WhatsApp Verified",
    "Consent Given",
    "Consent Withdrawn",
    "Registration Mode",
    "Verification Status",
    "Height (cm)",
    "Weight (kg)",
    "BMI (kg/m2)",
    "Systolic BP (mmHg)",
    "Diastolic BP (mmHg)",
    "SpO2 (%)",
    "Temperature (C)",
    "Measurement Operator",
    "Healthcare Reviewer",
    "Review Status",
    "Follow-up Recommended",
    "Screened At",
]


def _student_row(student: Student) -> List[str]:
    latest: HealthScreening | None = None
    if student.screenings:
        latest = sorted(student.screenings, key=lambda s: s.screened_at, reverse=True)[0]

    return [
        student.registration_number or "",
        student.student_id_code,
        student.full_name,
        str(student.age_years),
        student.sex.value,
        student.class_name,
        student.section,
        student.guardian_name,
        student.guardian_whatsapp,
        "Yes" if student.whatsapp_verified else "No",
        "Yes" if student.consent_given else "No",
        "Yes" if student.consent_withdrawn else "No",
        student.registration_mode.value,
        student.verification_status.value,
        f"{latest.height_cm:.1f}" if latest else "",
        f"{latest.weight_kg:.1f}" if latest else "",
        f"{latest.bmi:.2f}" if latest else "",
        str(latest.systolic_bp) if latest else "",
        str(latest.diastolic_bp) if latest else "",
        f"{latest.spo2_percent:.1f}" if latest else "",
        f"{latest.temperature_c:.1f}" if latest else "",
        latest.measurement_operator_name if latest else "",
        latest.professional_reviewer_name or "" if latest else "",
        latest.review_status.value if latest else "",
        ("Yes" if latest.follow_up_recommended else "No") if latest else "",
        latest.screened_at.isoformat() if latest else "",
    ]


def export_students_csv(students: List[Student]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(EXPORT_HEADERS)
    for student in students:
        writer.writerow(_student_row(student))
    return buf.getvalue().encode("utf-8-sig")


def export_students_xlsx(students: List[Student]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Health Camp Records"

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(EXPORT_HEADERS)
    for col_idx in range(1, len(EXPORT_HEADERS) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for student in students:
        ws.append(_student_row(student))

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 36)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
