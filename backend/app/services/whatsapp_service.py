import os
import re
from typing import Optional, Tuple
from urllib.parse import quote
import httpx

from app.core.config import settings
from app.models.models import CampSettings, HealthReport, Student


def build_manual_whatsapp_url(student: Student, camp_settings: CampSettings, report: HealthReport) -> str:
    digits = re.sub(r"\D", "", student.guardian_whatsapp)
    recipient_name = student.full_name if student.participant_type == "teacher" else student.guardian_name
    message = (
        f"Hello {recipient_name}, this is {camp_settings.school_name}. "
        f"The individual health screening summary ({report.report_code}) for "
        f"{student.full_name} (Reg: {student.registration_number}) from "
        f"{camp_settings.camp_name} is ready. We are sharing the confidential PDF document directly in this chat."
    )
    return f"https://wa.me/{digits}?text={quote(message)}"


def send_pdf_via_whatsapp_cloud_api(
    student: Student,
    report: HealthReport,
    camp_settings: CampSettings,
) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Upload PDF to WhatsApp Business Cloud API media endpoint and dispatch document message.
    Returns (success, provider_message_id, error_detail).
    """
    if not settings.WHATSAPP_ENABLED or not settings.WHATSAPP_PHONE_NUMBER_ID or not settings.WHATSAPP_ACCESS_TOKEN:
        return (
            False,
            None,
            "WhatsApp Business Cloud API is not configured. Use manual WhatsApp sharing fallback.",
        )

    if not os.path.exists(report.file_path):
        return False, None, "Report PDF file not found on server."

    base_url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{settings.WHATSAPP_PHONE_NUMBER_ID}"
    headers = {"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}"}
    recipient_digits = re.sub(r"\D", "", student.guardian_whatsapp)

    try:
        with httpx.Client(timeout=20.0) as client:
            with open(report.file_path, "rb") as pdf_file:
                files = {
                    "file": (f"{report.report_code}.pdf", pdf_file, "application/pdf"),
                    "messaging_product": (None, "whatsapp"),
                }
                media_resp = client.post(f"{base_url}/media", headers=headers, files=files)

            if media_resp.status_code >= 400:
                return False, None, f"Media upload failed ({media_resp.status_code}): {media_resp.text[:200]}"

            media_id = media_resp.json().get("id")
            if not media_id:
                return False, None, "Media upload succeeded but no media ID returned."

            caption = (
                f"{camp_settings.school_name} — {camp_settings.camp_name} Health Report "
                f"for {student.full_name} ({student.registration_number})."
            )
            payload = {
                "messaging_product": "whatsapp",
                "to": recipient_digits,
                "type": "document",
                "document": {
                    "id": media_id,
                    "filename": f"{report.report_code}.pdf",
                    "caption": caption,
                },
            }
            msg_resp = client.post(
                f"{base_url}/messages",
                headers={**headers, "Content-Type": "application/json"},
                json=payload,
            )
            if msg_resp.status_code >= 400:
                return False, None, f"Message send failed ({msg_resp.status_code}): {msg_resp.text[:200]}"

            messages = msg_resp.json().get("messages", [])
            msg_id = messages[0].get("id") if messages else None
            return True, msg_id, None
    except Exception as exc:
        return False, None, f"WhatsApp Cloud API error: {str(exc)}"
