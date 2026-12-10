import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_owner
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import RoleCode
from app.core.redis_store import get_redis
from app.core.security import utcnow
from app.models.entities import AuditLog, Session, TrustedDevice
from app.schemas.domain import DeviceOut, DeviceRegisterRequest

router = APIRouter(tags=["Devices & Security"])


@router.post("/devices/register", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
async def register_device(
    payload: DeviceRegisterRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    existing = (
        await db.execute(
            select(TrustedDevice).where(TrustedDevice.device_registration_id == payload.device_registration_id)
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.user_id != ctx.user.id:
            raise AppError(status_code=status.HTTP_409_CONFLICT, code="DEVICE_ID_CONFLICT", message="Device ID conflict.")
        return existing

    auto_approve = ctx.role in (RoleCode.INSTITUTE_OWNER, RoleCode.STUDENT, RoleCode.PARENT_GUARDIAN, None)
    device = TrustedDevice(
        user_id=ctx.user.id,
        institute_id=ctx.institute_id,
        device_registration_id=payload.device_registration_id,
        device_label=payload.device_label.strip(),
        platform=payload.platform,
        status="APPROVED" if auto_approve else "PENDING",
        approved_at=utcnow() if auto_approve else None,
    )
    db.add(device)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="DEVICE_REGISTERED",
        resource_type="trusted_device",
        resource_id=device.id,
        after_state={"platform": payload.platform, "status": device.status},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(device)
    return device


@router.get("/devices", response_model=list[DeviceOut])
async def list_devices(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.role == RoleCode.INSTITUTE_OWNER and ctx.institute_id is not None:
        stmt = select(TrustedDevice).where(TrustedDevice.institute_id == ctx.institute_id)
    else:
        stmt = select(TrustedDevice).where(TrustedDevice.user_id == ctx.user.id)
    return list((await db.execute(stmt.order_by(TrustedDevice.created_at.desc()))).scalars().all())


@router.post("/devices/{device_id}/approve", response_model=DeviceOut)
async def approve_device(
    device_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    device = (
        await db.execute(
            select(TrustedDevice).where(
                TrustedDevice.id == device_id,
                TrustedDevice.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if device is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="DEVICE_NOT_FOUND", message="Device not found.")
    device.status = "APPROVED"
    device.approved_at = utcnow()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="DEVICE_APPROVED",
        resource_type="trusted_device",
        resource_id=device.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(device)
    return device


@router.delete("/devices/{device_id}")
async def revoke_device(
    device_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    device = (await db.execute(select(TrustedDevice).where(TrustedDevice.id == device_id))).scalar_one_or_none()
    if device is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="DEVICE_NOT_FOUND", message="Device not found.")
    if device.user_id != ctx.user.id and not (
        ctx.role == RoleCode.INSTITUTE_OWNER and device.institute_id == ctx.institute_id
    ):
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Cannot revoke another user's device.")

    device.status = "REVOKED"
    device.revoked_at = utcnow()

    settings = get_settings()
    redis = get_redis()
    sessions = (
        await db.execute(
            select(Session).where(Session.device_id == device.id, Session.revoked_at.is_(None))
        )
    ).scalars().all()
    for sess in sessions:
        sess.revoked_at = utcnow()
        await redis.set(f"revoked_session:{sess.token_hash}", "1", ex=settings.session_ttl_minutes * 60)

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="DEVICE_REVOKED",
        resource_type="trusted_device",
        resource_id=device.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"revoked": True}


@router.get("/security/sessions")
async def list_sessions(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.role == RoleCode.INSTITUTE_OWNER and ctx.institute_id is not None:
        stmt = select(Session).where(Session.institute_id == ctx.institute_id, Session.revoked_at.is_(None))
    else:
        stmt = select(Session).where(Session.user_id == ctx.user.id, Session.revoked_at.is_(None))
    rows = (await db.execute(stmt.order_by(Session.created_at.desc()).limit(50))).scalars().all()
    return [
        {
            "id": str(s.id),
            "user_id": str(s.user_id),
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "mfa_verified": s.mfa_verified,
            "expires_at": s.expires_at,
            "created_at": s.created_at,
        }
        for s in rows
    ]


@router.get("/security/login-history")
async def login_history(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AuditLog).where(
        AuditLog.action.in_(["AUTH_LOGIN_SUCCESS", "AUTH_LOGIN_FAILED", "AUTH_MFA_VERIFIED"])
    )
    if ctx.role == RoleCode.INSTITUTE_OWNER and ctx.institute_id is not None:
        stmt = stmt.where(AuditLog.institute_id == ctx.institute_id)
    else:
        stmt = stmt.where(AuditLog.actor_user_id == ctx.user.id)
    rows = (await db.execute(stmt.order_by(AuditLog.created_at.desc()).limit(50))).scalars().all()
    return [
        {
            "id": str(r.id),
            "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
            "action": r.action,
            "ip_address": r.ip_address,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/audit-logs")
async def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.institute_id == ctx.institute_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "before_state": r.before_state,
            "after_state": r.after_state,
            "ip_address": r.ip_address,
            "created_at": r.created_at,
        }
        for r in rows
    ]
