import os
from datetime import datetime, timezone
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import settings
from app.models.models import CampSettings, HealthScreening, Student


def ensure_reports_dir() -> str:
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    return settings.REPORTS_DIR


def _build_screening_brief(student: Student, screening: HealthScreening) -> str:
    """Build a concise, data-driven informational brief without adult thresholds or diagnosis."""
    is_teacher = student.participant_type == "teacher"
    role_desc = f"teacher ({student.class_name})" if is_teacher else f"Class {student.class_name}-{student.section} student"

    temp_note = (
        f"body temperature ({screening.temperature_c:.1f} °C) is within the typical resting camp range"
        if 36.0 <= screening.temperature_c <= 37.5
        else f"body temperature ({screening.temperature_c:.1f} °C) was recorded outside the typical 36.0–37.5 °C resting range and may warrant a repeat check"
    )
    spo2_note = (
        f"resting oxygen saturation (SpO<sub>2</sub> {screening.spo2_percent:.1f}%)"
        if screening.spo2_percent >= 95.0
        else f"resting oxygen saturation (SpO<sub>2</sub> {screening.spo2_percent:.1f}%, below 95%)"
    )

    if is_teacher:
        guidance = (
            "These measurements are provided for personal wellness awareness during the school camp; "
            "share this summary with a qualified physician if you wish to follow up on any reading."
        )
    else:
        guidance = (
            "For children and adolescents, BMI and blood pressure must be interpreted against age- and "
            "sex-specific pediatric growth percentiles by a qualified healthcare professional rather than adult thresholds."
        )

    return (
        f"During the camp on {screening.screened_at.strftime('%d %b %Y')}, {student.full_name} "
        f"({student.age_years} years, {role_desc}) recorded a height of {screening.height_cm:.1f} cm, "
        f"weight of {screening.weight_kg:.1f} kg (calculated BMI: {screening.bmi:.2f} kg/m²), "
        f"blood pressure of {screening.systolic_bp}/{screening.diastolic_bp} mmHg, "
        f"{spo2_note}, and {temp_note}. {guidance}"
    )


def _build_vitals_visual(screening: HealthScreening) -> Drawing:
    """Create a clean vector visual snapshot of recorded SpO2 and Temperature (no adult diagnostic cutoffs)."""
    d = Drawing(174 * mm, 26 * mm)
    navy = colors.HexColor("#0F172A")
    teal = colors.HexColor("#0D9488")
    sky = colors.HexColor("#0284C7")
    track = colors.HexColor("#E2E8F0")
    muted = colors.HexColor("#64748B")
    card_bg = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")

    # Background card
    d.add(Rect(0, 0, 174 * mm, 25 * mm, rx=4, ry=4, fillColor=card_bg, strokeColor=border, strokeWidth=0.6))

    # Left meter: SpO2 (80% - 100%)
    d.add(String(6 * mm, 18.5 * mm, f"SpO2 Saturation: {screening.spo2_percent:.1f}%", fontName="Helvetica-Bold", fontSize=8.5, fillColor=navy))
    d.add(Rect(6 * mm, 11 * mm, 74 * mm, 4.5 * mm, rx=2, ry=2, fillColor=track, strokeWidth=0))
    spo2_ratio = max(0.0, min(1.0, (screening.spo2_percent - 80.0) / 20.0))
    d.add(Rect(6 * mm, 11 * mm, max(4 * mm, 74 * mm * spo2_ratio), 4.5 * mm, rx=2, ry=2, fillColor=teal, strokeWidth=0))
    d.add(String(6 * mm, 5 * mm, "Scale: 80% — 100% (Pulse oximetry at rest)", fontName="Helvetica", fontSize=7, fillColor=muted))

    # Right meter: Body Temperature (35°C - 40°C)
    d.add(String(92 * mm, 18.5 * mm, f"Body Temperature: {screening.temperature_c:.1f} °C", fontName="Helvetica-Bold", fontSize=8.5, fillColor=navy))
    d.add(Rect(92 * mm, 11 * mm, 74 * mm, 4.5 * mm, rx=2, ry=2, fillColor=track, strokeWidth=0))
    temp_ratio = max(0.0, min(1.0, (screening.temperature_c - 35.0) / 5.0))
    d.add(Rect(92 * mm, 11 * mm, max(4 * mm, 74 * mm * temp_ratio), 4.5 * mm, rx=2, ry=2, fillColor=sky, strokeWidth=0))
    d.add(String(92 * mm, 5 * mm, "Scale: 35.0 °C — 40.0 °C (Camp thermometer reading)", fontName="Helvetica", fontSize=7, fillColor=muted))

    return d


def generate_student_report_pdf(
    student: Student,
    screening: HealthScreening,
    camp_settings: CampSettings,
    report_code: str,
) -> str:
    """Generate a modern, card-based, pediatric-safe PDF health camp report."""
    reports_dir = ensure_reports_dir()
    filename = f"{report_code}.pdf"
    file_path = os.path.join(reports_dir, filename)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Health Camp Report - {student.registration_number or student.student_id_code}",
    )

    styles = getSampleStyleSheet()
    brand_navy = colors.HexColor("#0F172A")
    brand_teal = colors.HexColor("#0D9488")
    teal_soft = colors.HexColor("#F0FDFA")
    slate_bg = colors.HexColor("#F8FAFC")
    border_col = colors.HexColor("#CBD5E1")
    muted_col = colors.HexColor("#475569")
    amber_bg = colors.HexColor("#FFFBEB")
    amber_border = colors.HexColor("#F59E0B")

    title_style = ParagraphStyle(
        "SchoolTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.white,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "CampSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#99F6E4"),
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=10,
        leading=13,
        textColor=brand_teal,
        fontName="Helvetica-Bold",
        spaceBefore=4,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=brand_navy,
    )
    muted_style = ParagraphStyle(
        "MutedText",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=muted_col,
    )
    kpi_label_style = ParagraphStyle(
        "KpiLabel",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=muted_col,
        fontName="Helvetica-Bold",
    )
    kpi_val_style = ParagraphStyle(
        "KpiVal",
        parent=styles["Normal"],
        fontSize=14,
        leading=17,
        textColor=brand_navy,
        fontName="Helvetica-Bold",
    )

    elements = []

    # School Branding Banner + Teal Accent Strip
    banner_data = [
        [
            Paragraph(f"{camp_settings.school_name}", title_style),
            Paragraph(
                f"<b>Report ID:</b> {report_code}<br/>"
                f"<b>Camp Date:</b> {screening.screened_at.strftime('%d %b %Y')}",
                ParagraphStyle(
                    "BannerRight",
                    parent=styles["Normal"],
                    fontSize=8.5,
                    leading=12,
                    textColor=colors.white,
                    alignment=2,
                ),
            ),
        ],
        [
            Paragraph(f"{camp_settings.camp_name} — Individual Health Screening Summary", subtitle_style),
            "",
        ],
    ]
    banner_table = Table(banner_data, colWidths=[114 * mm, 60 * mm])
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), brand_navy),
                ("SPAN", (0, 1), (1, 1)),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 1), (1, 1), 3, brand_teal),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 5 * mm))

    # Participant Details Card
    elements.append(Paragraph("PARTICIPANT DETAILS", section_heading))
    is_teacher = student.participant_type == "teacher"
    role_label = "Department" if is_teacher else "Class & Section"
    role_value = student.class_name if is_teacher else f"Class {student.class_name} - {student.section}"
    contact_label = "Participant Type" if is_teacher else "Guardian Name"
    contact_value = "Faculty / Teacher" if is_teacher else student.guardian_name

    student_rows = [
        [
            Paragraph("<b>Registration No.</b>", body_style),
            Paragraph(f"<b>{student.registration_number or 'Pending'}</b>", body_style),
            Paragraph("<b>School ID</b>", body_style),
            Paragraph(student.student_id_code, body_style),
        ],
        [
            Paragraph("<b>Participant Name</b>", body_style),
            Paragraph(student.full_name, body_style),
            Paragraph(f"<b>{role_label}</b>", body_style),
            Paragraph(role_value, body_style),
        ],
        [
            Paragraph("<b>Age / Sex</b>", body_style),
            Paragraph(f"{student.age_years} years / {student.sex.value.capitalize()}", body_style),
            Paragraph(f"<b>{contact_label}</b>", body_style),
            Paragraph(contact_value, body_style),
        ],
    ]
    student_table = Table(student_rows, colWidths=[34 * mm, 53 * mm, 36 * mm, 51 * mm])
    student_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), slate_bg),
                ("BACKGROUND", (2, 0), (2, -1), slate_bg),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(student_table)
    elements.append(Spacer(1, 5 * mm))

    # 3x2 KPI Cards Grid for Recorded Measurements
    elements.append(Paragraph("SCREENING SNAPSHOT", section_heading))

    def kpi_cell(title: str, value: str, note: str) -> list:
        return [
            Paragraph(title.upper(), kpi_label_style),
            Spacer(1, 1.5 * mm),
            Paragraph(value, kpi_val_style),
            Spacer(1, 1 * mm),
            Paragraph(note, muted_style),
        ]

    kpi_grid = [
        [
            kpi_cell("Height", f"{screening.height_cm:.1f} cm", "Standing height"),
            kpi_cell("Weight", f"{screening.weight_kg:.1f} kg", "Calibrated scale"),
            kpi_cell("Body Mass Index (BMI)", f"{screening.bmi:.2f} kg/m²", "Calculated numeric value"),
        ],
        [
            kpi_cell("Blood Pressure", f"{screening.systolic_bp}/{screening.diastolic_bp} mmHg", "Systolic / Diastolic"),
            kpi_cell("Oxygen (SpO<sub>2</sub>)", f"{screening.spo2_percent:.1f} %", "Pulse oximetry at rest"),
            kpi_cell("Temperature", f"{screening.temperature_c:.1f} °C", "Camp thermometer"),
        ],
    ]
    kpi_table = Table(kpi_grid, colWidths=[58 * mm, 58 * mm, 58 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), teal_soft),
                ("BACKGROUND", (1, 0), (1, 0), slate_bg),
                ("BACKGROUND", (0, 1), (0, 1), slate_bg),
                ("BACKGROUND", (2, 1), (2, 1), slate_bg),
                ("BOX", (0, 0), (-1, -1), 0.7, border_col),
                ("INNERGRID", (0, 0), (-1, -1), 0.7, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 4 * mm))

    # Vector Meter Visual
    elements.append(_build_vitals_visual(screening))
    elements.append(Spacer(1, 4 * mm))

    # Data-Driven Summary Brief
    elements.append(Paragraph("SCREENING SUMMARY BRIEF", section_heading))
    brief_table = Table(
        [[Paragraph(_build_screening_brief(student, screening), body_style)]],
        colWidths=[174 * mm],
    )
    brief_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), teal_soft),
                ("BOX", (0, 0), (-1, -1), 0.7, brand_teal),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elements.append(brief_table)
    elements.append(Spacer(1, 4 * mm))

    # Camp Recording & Supervision Notes
    elements.append(Paragraph("CAMP RECORDING & SUPERVISION NOTES", section_heading))
    notes_text = screening.clinical_notes or "No additional camp remarks recorded."

    review_rows = [
        [
            Paragraph("<b>Measurement Operator</b>", body_style),
            Paragraph(screening.measurement_operator_name, body_style),
            Paragraph("<b>Recorded On</b>", body_style),
            Paragraph(screening.screened_at.strftime("%d %b %Y, %H:%M UTC"), body_style),
        ],
        [
            Paragraph("<b>Pediatric Guidance</b>", body_style),
            Paragraph(
                "BMI and blood pressure for children must be evaluated using age- and sex-specific growth "
                "percentiles by a qualified healthcare professional (adult thresholds do not apply).",
                muted_style,
            ),
            "",
            "",
        ],
        [
            Paragraph("<b>Camp Notes</b>", body_style),
            Paragraph(notes_text, body_style),
            "",
            "",
        ],
    ]
    review_table = Table(review_rows, colWidths=[38 * mm, 52 * mm, 28 * mm, 56 * mm])
    review_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), slate_bg),
                ("BACKGROUND", (2, 0), (2, 0), slate_bg),
                ("SPAN", (1, 1), (3, 1)),
                ("SPAN", (1, 2), (3, 2)),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(review_table)
    elements.append(Spacer(1, 5 * mm))

    # Medical Disclaimer Box
    disclaimer_table = Table(
        [
            [
                Paragraph(
                    f"<b>INFORMATIONAL &amp; PRIVACY NOTICE:</b> {camp_settings.medical_disclaimer}<br/>"
                    f"Generated on {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')} for confidential participant/guardian review.",
                    muted_style,
                )
            ]
        ],
        colWidths=[174 * mm],
    )
    disclaimer_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), amber_bg),
                ("BOX", (0, 0), (-1, -1), 0.8, amber_border),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elements.append(disclaimer_table)

    doc.build(elements)
    return file_path
