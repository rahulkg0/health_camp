import os
from datetime import datetime, timezone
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


def generate_student_report_pdf(
    student: Student,
    screening: HealthScreening,
    camp_settings: CampSettings,
    report_code: str,
) -> str:
    """Generate a professional, pediatric-appropriate PDF health camp report."""
    reports_dir = ensure_reports_dir()
    filename = f"{report_code}.pdf"
    file_path = os.path.join(reports_dir, filename)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Health Camp Report - {student.registration_number or student.student_id_code}",
    )

    styles = getSampleStyleSheet()
    brand_navy = colors.HexColor("#0F172A")
    brand_teal = colors.HexColor("#0D9488")
    slate_bg = colors.HexColor("#F8FAFC")
    border_col = colors.HexColor("#CBD5E1")
    muted_col = colors.HexColor("#475569")
    amber_bg = colors.HexColor("#FEF3C7")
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
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#CCFBF1"),
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=brand_navy,
        fontName="Helvetica-Bold",
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=brand_navy,
    )
    muted_style = ParagraphStyle(
        "MutedText",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=muted_col,
    )

    elements = []

    # School Branding Banner
    banner_data = [
        [
            Paragraph(f"{camp_settings.school_name}", title_style),
            Paragraph(
                f"<b>Report ID:</b> {report_code}<br/>"
                f"<b>Date:</b> {screening.screened_at.strftime('%d %b %Y')}",
                ParagraphStyle(
                    "BannerRight",
                    parent=styles["Normal"],
                    fontSize=9,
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
    banner_table = Table(banner_data, colWidths=[115 * mm, 59 * mm])
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), brand_navy),
                ("SPAN", (0, 1), (1, 1)),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 8 * mm))

    # Participant Details Section
    elements.append(Paragraph("PARTICIPANT & CONTACT DETAILS", section_heading))
    student_rows = [
        [
            Paragraph("<b>Registration No.</b>", body_style),
            Paragraph(student.registration_number or "Pending", body_style),
            Paragraph("<b>School ID</b>", body_style),
            Paragraph(student.student_id_code, body_style),
        ],
        [
            Paragraph("<b>Participant Name</b>", body_style),
            Paragraph(student.full_name, body_style),
            Paragraph("<b>Class / Role</b>", body_style),
            Paragraph(
                "Teacher" if student.participant_type == "teacher" else f"Class {student.class_name} - {student.section}",
                body_style,
            ),
        ],
        [
            Paragraph("<b>Age / Sex</b>", body_style),
            Paragraph(f"{student.age_years} years / {student.sex.value.capitalize()}", body_style),
            Paragraph("<b>Guardian / Contact</b>", body_style),
            Paragraph(student.guardian_name, body_style),
        ],
    ]
    student_table = Table(student_rows, colWidths=[34 * mm, 53 * mm, 36 * mm, 51 * mm])
    student_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), slate_bg),
                ("BACKGROUND", (2, 0), (2, -1), slate_bg),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(student_table)
    elements.append(Spacer(1, 6 * mm))

    # Measurements Section
    elements.append(Paragraph("RECORDED VITAL SIGNS & ANTHROPOMETRY", section_heading))
    vitals_rows = [
        [
            Paragraph("<b>Parameter</b>", body_style),
            Paragraph("<b>Recorded Value</b>", body_style),
            Paragraph("<b>Measurement Notes</b>", body_style),
        ],
        [
            Paragraph("Height", body_style),
            Paragraph(f"{screening.height_cm:.1f} cm", body_style),
            Paragraph("Standing height measured during camp", muted_style),
        ],
        [
            Paragraph("Weight", body_style),
            Paragraph(f"{screening.weight_kg:.1f} kg", body_style),
            Paragraph("Calibrated scale measurement", muted_style),
        ],
        [
            Paragraph("Body Mass Index (BMI)", body_style),
            Paragraph(f"{screening.bmi:.2f} kg/m²", body_style),
            Paragraph(
                "Calculated value only. Pediatric BMI must be interpreted using age- and sex-specific "
                "growth percentiles by a clinician (adult cutoffs do not apply).",
                muted_style,
            ),
        ],
        [
            Paragraph("Blood Pressure (BP)", body_style),
            Paragraph(f"{screening.systolic_bp} / {screening.diastolic_bp} mmHg", body_style),
            Paragraph("Pediatric BP interpretation depends on age, sex, and height percentile.", muted_style),
        ],
        [
            Paragraph("Oxygen Saturation (SpO<sub>2</sub>)", body_style),
            Paragraph(f"{screening.spo2_percent:.1f} %", body_style),
            Paragraph("Pulse oximetry reading at rest", muted_style),
        ],
        [
            Paragraph("Body Temperature", body_style),
            Paragraph(f"{screening.temperature_c:.1f} °C", body_style),
            Paragraph("Non-contact / digital thermometer reading", muted_style),
        ],
    ]
    vitals_table = Table(vitals_rows, colWidths=[46 * mm, 38 * mm, 90 * mm])
    vitals_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), brand_teal),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, slate_bg]),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(vitals_table)
    elements.append(Spacer(1, 6 * mm))

    # Camp Recording & Supervision Notes
    elements.append(Paragraph("CAMP RECORDING & SUPERVISION NOTES", section_heading))
    notes_text = screening.clinical_notes or "No additional camp remarks recorded."

    review_rows = [
        [
            Paragraph("<b>Measurement Operator</b>", body_style),
            Paragraph(screening.measurement_operator_name, body_style),
            Paragraph("<b>Camp Date</b>", body_style),
            Paragraph(screening.screened_at.strftime("%d %b %Y"), body_style),
        ],
        [
            Paragraph("<b>Report Scope</b>", body_style),
            Paragraph(
                "Informational school health camp measurements recorded under school supervision. "
                "No automatic diagnosis or adult thresholds applied.",
                body_style,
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
    review_table = Table(review_rows, colWidths=[38 * mm, 52 * mm, 32 * mm, 52 * mm])
    review_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), slate_bg),
                ("BACKGROUND", (2, 0), (2, 0), slate_bg),
                ("SPAN", (1, 1), (3, 1)),
                ("SPAN", (1, 2), (3, 2)),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(review_table)
    elements.append(Spacer(1, 7 * mm))

    # Medical Disclaimer Box
    disclaimer_table = Table(
        [
            [
                Paragraph(
                    f"<b>MEDICAL & PRIVACY DISCLAIMER:</b> {camp_settings.medical_disclaimer}<br/>"
                    f"Generated on {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')} for confidential guardian review.",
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
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(disclaimer_table)

    doc.build(elements)
    return file_path
