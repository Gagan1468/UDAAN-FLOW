import hashlib
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_owner, require_permissions
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import OWNER_ONLY_PERMISSIONS, PermissionCode, RoleCode
from app.core.redis_store import get_redis
from app.core.security import hash_password, utcnow
from app.models.entities import (
    AdminAppointment,
    AuthorizationDocument,
    Membership,
    Role,
    Session,
    User,
)
from app.schemas.domain import (
    AdminAppointmentCreate,
    AdminAppointmentOut,
    StaffInviteRequest,
    StaffStatusUpdate,
)

router = APIRouter(tags=["Staff & Administrator Appointments"])

ALLOWED_DOC_SIGNATURES = {
    "application/pdf": b"%PDF-",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
}


async def _revoke_user_institute_sessions(
    db: AsyncSession,
    user_id: uuid.UUID,
    institute_id: uuid.UUID,
) -> int:
    settings = get_settings()
    redis = get_redis()
    sessions = (
        await db.execute(
            select(Session).where(
                Session.user_id == user_id,
                Session.institute_id == institute_id,
                Session.revoked_at.is_(None),
            )
        )
    ).scalars().all()
    now = utcnow()
    for sess in sessions:
        sess.revoked_at = now
        await redis.set(f"revoked_session:{sess.token_hash}", "1", ex=settings.session_ttl_minutes * 60)
    return len(sessions)


@router.post("/staff/invite", status_code=status.HTTP_201_CREATED)
async def invite_staff(
    payload: StaffInviteRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.STAFF_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            phone=payload.phone,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(payload.temporary_password),
            is_verified=True,
        )
        db.add(user)
        await db.flush()

    existing_mem = (
        await db.execute(
            select(Membership).where(Membership.institute_id == ctx.institute_id, Membership.user_id == user.id)
        )
    ).scalar_one_or_none()
    if existing_mem is not None:
        raise AppError(status_code=status.HTTP_409_CONFLICT, code="ALREADY_MEMBER", message="User is already a member.")

    staff_role = (await db.execute(select(Role).where(Role.code == RoleCode.ADMISSION_STAFF.value))).scalar_one()
    db.add(
        Membership(
            institute_id=ctx.institute_id,
            user_id=user.id,
            role_id=staff_role.id,
            status="ACTIVE",
        )
    )
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="STAFF_INVITED",
        resource_type="user",
        resource_id=user.id,
        after_state={"role": RoleCode.ADMISSION_STAFF.value},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"user_id": str(user.id), "email": user.email, "role": RoleCode.ADMISSION_STAFF.value}


@router.get("/staff")
async def list_staff(
    ctx: AuthContext = Depends(require_permissions(PermissionCode.STAFF_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(User.id, User.email, User.full_name, Role.code, Membership.status)
            .join(Membership, Membership.user_id == User.id)
            .join(Role, Membership.role_id == Role.id)
            .where(
                Membership.institute_id == ctx.institute_id,
                Role.code.in_([RoleCode.INSTITUTE_OWNER.value, RoleCode.ADMINISTRATOR.value, RoleCode.ADMISSION_STAFF.value]),
            )
        )
    ).all()
    return [
        {"user_id": str(r[0]), "email": r[1], "full_name": r[2], "role": r[3], "status": r[4]}
        for r in rows
    ]


@router.patch("/staff/{user_id}/status")
async def update_staff_status(
    user_id: uuid.UUID,
    payload: StaffStatusUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.STAFF_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(Membership, Role)
            .join(Role, Membership.role_id == Role.id)
            .where(Membership.institute_id == ctx.institute_id, Membership.user_id == user_id)
        )
    ).first()
    if row is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="MEMBER_NOT_FOUND", message="Staff member not found.")
    membership, role_obj = row
    if role_obj.code == RoleCode.INSTITUTE_OWNER.value:
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="CANNOT_MODIFY_OWNER", message="Cannot modify owner status.")

    membership.status = payload.status
    if payload.status in ("SUSPENDED", "REVOKED"):
        await _revoke_user_institute_sessions(db, user_id, ctx.institute_id)

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="STAFF_STATUS_UPDATED",
        resource_type="membership",
        resource_id=membership.id,
        after_state={"status": payload.status},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"user_id": str(user_id), "status": payload.status}


@router.post("/admin-appointments", response_model=AdminAppointmentOut, status_code=status.HTTP_201_CREATED)
async def create_admin_appointment(
    payload: AdminAppointmentCreate,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    email = payload.appointee_email.lower()
    appointee = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if appointee is None:
        appointee = User(
            email=email,
            full_name=payload.appointee_full_name.strip(),
            password_hash=hash_password(payload.temporary_password),
            is_verified=False,
        )
        db.add(appointee)
        await db.flush()

    admin_role = (await db.execute(select(Role).where(Role.code == RoleCode.ADMINISTRATOR.value))).scalar_one()
    owner_only_vals = {p.value for p in OWNER_ONLY_PERMISSIONS}
    safe_perms = [p for p in payload.scoped_permissions if p not in owner_only_vals]

    appt = AdminAppointment(
        institute_id=ctx.institute_id,
        appointee_user_id=appointee.id,
        appointed_by_owner_id=ctx.user.id,
        role_id=admin_role.id,
        scoped_permissions=safe_perms,
        status="PENDING_APPOINTEE_VERIFY",
    )
    db.add(appt)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ADMIN_APPOINTMENT_CREATED",
        resource_type="admin_appointment",
        resource_id=appt.id,
        after_state={"appointee_user_id": str(appointee.id), "scoped_permissions": safe_perms},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(appt)
    return appt


@router.get("/admin-appointments", response_model=list[AdminAppointmentOut])
async def list_admin_appointments(
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    return list(
        (
            await db.execute(
                select(AdminAppointment)
                .where(AdminAppointment.institute_id == ctx.institute_id)
                .order_by(AdminAppointment.created_at.desc())
            )
        )
        .scalars()
        .all()
    )


@router.post("/admin-appointments/{appointment_id}/accept", response_model=AdminAppointmentOut)
async def accept_admin_appointment(
    appointment_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    appt = (
        await db.execute(
            select(AdminAppointment).where(
                AdminAppointment.id == appointment_id,
                AdminAppointment.appointee_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if appt is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="APPOINTMENT_NOT_FOUND", message="Appointment not found.")
    if appt.status != "PENDING_APPOINTEE_VERIFY":
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="INVALID_STATE", message="Appointment cannot be accepted in its current state.")

    ctx.user.is_verified = True
    appt.status = "PENDING_OWNER_APPROVAL"
    await write_audit_log(
        db,
        institute_id=appt.institute_id,
        actor_user_id=ctx.user.id,
        action="ADMIN_APPOINTMENT_ACCEPTED",
        resource_type="admin_appointment",
        resource_id=appt.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(appt)
    return appt


@router.post("/admin-appointments/{appointment_id}/approve", response_model=AdminAppointmentOut)
async def approve_admin_appointment(
    appointment_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    appt = (
        await db.execute(
            select(AdminAppointment).where(
                AdminAppointment.id == appointment_id,
                AdminAppointment.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if appt is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="APPOINTMENT_NOT_FOUND", message="Appointment not found.")
    if appt.status == "REVOKED":
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="APPOINTMENT_REVOKED", message="Cannot approve a revoked appointment.")

    appt.status = "ACTIVE"
    appt.approved_at = utcnow()

    existing_mem = (
        await db.execute(
            select(Membership).where(
                Membership.institute_id == ctx.institute_id,
                Membership.user_id == appt.appointee_user_id,
            )
        )
    ).scalar_one_or_none()
    if existing_mem is None:
        db.add(
            Membership(
                institute_id=ctx.institute_id,
                user_id=appt.appointee_user_id,
                role_id=appt.role_id,
                status="ACTIVE",
            )
        )
    else:
        existing_mem.role_id = appt.role_id
        existing_mem.status = "ACTIVE"

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ADMIN_APPOINTMENT_APPROVED",
        resource_type="admin_appointment",
        resource_id=appt.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(appt)
    return appt


@router.post("/admin-appointments/{appointment_id}/revoke", response_model=AdminAppointmentOut)
async def revoke_admin_appointment(
    appointment_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    appt = (
        await db.execute(
            select(AdminAppointment).where(
                AdminAppointment.id == appointment_id,
                AdminAppointment.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if appt is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="APPOINTMENT_NOT_FOUND", message="Appointment not found.")

    appt.status = "REVOKED"
    appt.revoked_at = utcnow()

    mem = (
        await db.execute(
            select(Membership).where(
                Membership.institute_id == ctx.institute_id,
                Membership.user_id == appt.appointee_user_id,
            )
        )
    ).scalar_one_or_none()
    if mem is not None:
        mem.status = "REVOKED"

    revoked_sessions = await _revoke_user_institute_sessions(db, appt.appointee_user_id, ctx.institute_id)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ADMIN_APPOINTMENT_REVOKED",
        resource_type="admin_appointment",
        resource_id=appt.id,
        after_state={"revoked_sessions": revoked_sessions},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(appt)
    return appt


@router.post("/admin-appointments/{appointment_id}/documents", status_code=status.HTTP_201_CREATED)
async def upload_authorization_document(
    appointment_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    appt = (
        await db.execute(
            select(AdminAppointment).where(
                AdminAppointment.id == appointment_id,
                AdminAppointment.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if appt is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="APPOINTMENT_NOT_FOUND", message="Appointment not found.")

    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise AppError(status_code=status.HTTP_413_CONTENT_TOO_LARGE, code="FILE_TOO_LARGE", message="File exceeds 5 MB limit.")

    mime = file.content_type or ""
    sig = ALLOWED_DOC_SIGNATURES.get(mime)
    if sig is None or not content.startswith(sig):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_FILE_TYPE",
            message="Only valid PDF, PNG, or JPEG authorization documents are allowed.",
        )

    storage_key = f"{ctx.institute_id}/{uuid.uuid4()}"
    upload_root = Path(settings.upload_dir)
    target_path = upload_root / storage_key
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(content)

    checksum = hashlib.sha256(content).hexdigest()
    safe_name = os.path.basename(file.filename or "document")[:255]

    doc = AuthorizationDocument(
        institute_id=ctx.institute_id,
        appointment_id=appt.id,
        storage_key=storage_key,
        original_filename=safe_name,
        mime_type=mime,
        file_size_bytes=len(content),
        sha256_checksum=checksum,
    )
    db.add(doc)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTHORIZATION_DOC_UPLOADED",
        resource_type="authorization_document",
        resource_id=doc.id,
        after_state={"sha256": checksum, "mime_type": mime},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(doc.id), "sha256_checksum": checksum, "mime_type": mime}
