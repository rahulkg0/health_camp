from datetime import datetime, timedelta, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_camp_settings, get_client_ip, require_roles
from app.core.database import get_db
from app.core.security import get_password_hash
from app.models.models import Student, User, UserRole
from app.schemas.schemas import (
    BackupInfoOut,
    CampSettingsOut,
    CampSettingsUpdate,
    RetentionRunOut,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.services.audit_service import log_audit
from app.services.backup_service import create_encrypted_backup, decrypt_backup_bytes, list_encrypted_backups
from app.services.qr_service import render_qr_png

router = APIRouter(prefix="/api/admin", tags=["Admin, Privacy & Backups"])


@router.get("/users", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[UserOut]:
    users = db.query(User).order_by(User.created_at.asc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> UserOut:
    if db.query(User).filter((User.username == payload.username) | (User.email == payload.email)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already exists")

    user = User(
        username=payload.username.strip(),
        full_name=payload.full_name.strip(),
        email=payload.email.strip(),
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        qualification=payload.qualification,
    )
    db.add(user)
    db.flush()
    log_audit(
        db,
        action="USER_CREATED",
        target_type="user",
        target_id=str(user.id),
        details=f"Created {user.username} ({user.role.value})",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role
    if payload.qualification is not None:
        user.qualification = payload.qualification
    if payload.is_active is not None:
        user.is_active = payload.is_active

    log_audit(
        db,
        action="USER_UPDATED",
        target_type="user",
        target_id=str(user.id),
        details=f"Updated user {user.username}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/settings", response_model=CampSettingsOut)
def read_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> CampSettingsOut:
    return CampSettingsOut.model_validate(get_camp_settings(db))


@router.patch("/settings", response_model=CampSettingsOut)
def update_settings(
    payload: CampSettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> CampSettingsOut:
    camp = get_camp_settings(db)
    if payload.school_name is not None:
        camp.school_name = payload.school_name
    if payload.camp_name is not None:
        camp.camp_name = payload.camp_name
    if payload.public_registration_open is not None:
        camp.public_registration_open = payload.public_registration_open
    if payload.retention_days is not None:
        camp.retention_days = payload.retention_days
    if payload.medical_disclaimer is not None:
        camp.medical_disclaimer = payload.medical_disclaimer

    log_audit(
        db,
        action="CAMP_SETTINGS_UPDATED",
        target_type="camp_settings",
        target_id=str(camp.id),
        details=f"retention_days={camp.retention_days}, public_open={camp.public_registration_open}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(camp)
    return CampSettingsOut.model_validate(camp)


@router.get("/camp-qr")
def get_public_camp_qr_poster_code(
    register_url: str,
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> Response:
    png_bytes = render_qr_png(register_url)
    return Response(content=png_bytes, media_type="image/png")


@router.post("/backups", response_model=BackupInfoOut, status_code=status.HTTP_201_CREATED)
def trigger_encrypted_backup(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> BackupInfoOut:
    info = create_encrypted_backup(db)
    log_audit(
        db,
        action="ENCRYPTED_BACKUP_CREATED",
        target_type="backup",
        target_id=info["filename"],
        details=f"Size={info['size_bytes']} bytes",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return BackupInfoOut(**info)


@router.get("/backups", response_model=List[BackupInfoOut])
def get_backups(
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> List[BackupInfoOut]:
    return [BackupInfoOut(**b) for b in list_encrypted_backups()]


@router.get("/backups/{filename}/verify-decrypt")
def verify_backup_decryption(
    filename: str,
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> dict:
    try:
        raw = decrypt_backup_bytes(filename)
        return {"filename": filename, "valid": True, "decrypted_bytes": len(raw)}
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found")
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Backup decryption failed")


@router.post("/retention/run", response_model=RetentionRunOut)
def run_data_retention(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
) -> RetentionRunOut:
    camp = get_camp_settings(db)
    cutoff = datetime.now(timezone.utc) - timedelta(days=camp.retention_days)
    expired_students = (
        db.query(Student)
        .filter(Student.created_at < cutoff, Student.is_anonymized == False)  # noqa: E712
        .all()
    )
    for st in expired_students:
        st.full_name = f"Anonymized Student #{st.id}"
        st.guardian_name = "Redacted"
        st.guardian_whatsapp = "+0000000000"
        st.is_anonymized = True

    log_audit(
        db,
        action="DATA_RETENTION_APPLIED",
        target_type="student",
        details=f"Anonymized {len(expired_students)} expired records older than {camp.retention_days} days",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return RetentionRunOut(
        anonymized_count=len(expired_students),
        retention_days=camp.retention_days,
        cutoff_date=cutoff.isoformat(),
    )
