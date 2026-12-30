import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_fernet
from app.models.models import AuditLog, CampSettings, HealthReport, HealthScreening, Student, WhatsAppLog


def ensure_backups_dir() -> str:
    os.makedirs(settings.BACKUPS_DIR, exist_ok=True)
    return settings.BACKUPS_DIR


def create_encrypted_backup(db: Session) -> Dict[str, Any]:
    ensure_backups_dir()
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%dT%H%M%SZ")
    filename = f"hc_backup_{timestamp}.enc"
    file_path = os.path.join(settings.BACKUPS_DIR, filename)

    payload = {
        "exported_at": now.isoformat(),
        "camp_settings": [
            {
                "id": c.id,
                "school_name": c.school_name,
                "camp_name": c.camp_name,
                "camp_code": c.camp_code,
                "retention_days": c.retention_days,
            }
            for c in db.query(CampSettings).all()
        ],
        "students": [
            {
                "id": s.id,
                "student_id_code": s.student_id_code,
                "registration_number": s.registration_number,
                "full_name": s.full_name,
                "age_years": s.age_years,
                "sex": s.sex.value,
                "class_name": s.class_name,
                "section": s.section,
                "guardian_name": s.guardian_name,
                "guardian_whatsapp": s.guardian_whatsapp,
                "whatsapp_verified": s.whatsapp_verified,
                "consent_given": s.consent_given,
                "consent_withdrawn": s.consent_withdrawn,
                "verification_status": s.verification_status.value,
                "is_anonymized": s.is_anonymized,
                "created_at": s.created_at.isoformat(),
            }
            for s in db.query(Student).all()
        ],
        "screenings": [
            {
                "id": sc.id,
                "student_id": sc.student_id,
                "height_cm": sc.height_cm,
                "weight_kg": sc.weight_kg,
                "bmi": sc.bmi,
                "systolic_bp": sc.systolic_bp,
                "diastolic_bp": sc.diastolic_bp,
                "spo2_percent": sc.spo2_percent,
                "temperature_c": sc.temperature_c,
                "measurement_operator_name": sc.measurement_operator_name,
                "professional_reviewer_name": sc.professional_reviewer_name,
                "review_status": sc.review_status.value,
                "follow_up_recommended": sc.follow_up_recommended,
                "screened_at": sc.screened_at.isoformat(),
            }
            for sc in db.query(HealthScreening).all()
        ],
        "reports_count": db.query(HealthReport).count(),
        "whatsapp_logs_count": db.query(WhatsAppLog).count(),
        "audit_logs_count": db.query(AuditLog).count(),
    }

    raw_bytes = json.dumps(payload, indent=2).encode("utf-8")
    encrypted_bytes = get_fernet().encrypt(raw_bytes)
    with open(file_path, "wb") as f:
        f.write(encrypted_bytes)

    return {
        "filename": filename,
        "created_at": now.isoformat(),
        "size_bytes": len(encrypted_bytes),
        "encrypted": True,
    }


def list_encrypted_backups() -> List[Dict[str, Any]]:
    backups_dir = ensure_backups_dir()
    items: List[Dict[str, Any]] = []
    for name in sorted(os.listdir(backups_dir), reverse=True):
        if name.endswith(".enc"):
            path = os.path.join(backups_dir, name)
            stat = os.stat(path)
            items.append(
                {
                    "filename": name,
                    "created_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "size_bytes": stat.st_size,
                    "encrypted": True,
                }
            )
    return items


def decrypt_backup_bytes(filename: str) -> bytes:
    safe_name = os.path.basename(filename)
    path = os.path.join(ensure_backups_dir(), safe_name)
    if not os.path.exists(path):
        raise FileNotFoundError("Backup file not found")
    with open(path, "rb") as f:
        encrypted = f.read()
    return get_fernet().decrypt(encrypted)
