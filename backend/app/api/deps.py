import ipaddress
import uuid
from dataclasses import dataclass

from fastapi import Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db, set_tenant_context
from app.core.exceptions import AppError
from app.core.rbac import (
    DEFAULT_ROLE_PERMISSIONS,
    OWNER_ONLY_PERMISSIONS,
    PermissionCode,
    RoleCode,
)
from app.core.redis_store import get_redis
from app.core.security import hash_token, utcnow, verify_csrf_token
from app.models.entities import AdminAppointment, Institute, Membership, Role, Session, User


@dataclass
class AuthContext:
    user: User
    session: Session
    institute_id: uuid.UUID | None
    role: RoleCode | None
    permissions: set[PermissionCode]
    via_cookie: bool


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _ip_in_allowlist(client_ip: str, cidrs: list[str]) -> bool:
    if not cidrs:
        return False
    try:
        addr = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    for cidr in cidrs:
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            if addr in net:
                return True
        except ValueError:
            continue
    return False


async def get_auth_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
    allow_unverified_mfa: bool = False,
) -> AuthContext:
    settings = get_settings()
    raw_token: str | None = None
    via_cookie = False

    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        raw_token = auth_header[len("Bearer ") :].strip()
    elif settings.session_cookie_name in request.cookies:
        raw_token = request.cookies.get(settings.session_cookie_name)
        via_cookie = True

    if not raw_token:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHENTICATED",
            message="Authentication credentials were not provided.",
        )

    token_hash = hash_token(raw_token)

    # Check Redis revocation cache first
    redis = get_redis()
    if await redis.exists(f"revoked_session:{token_hash}"):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="SESSION_REVOKED",
            message="Session has been revoked.",
        )

    # CSRF check for cookie-authenticated mutating requests
    if via_cookie and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        csrf_header = request.headers.get("X-CSRF-Token", "")
        if not csrf_header or not verify_csrf_token(token_hash, csrf_header):
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="CSRF_VALIDATION_FAILED",
                message="Invalid or missing CSRF token.",
            )

    session = (
        await db.execute(select(Session).where(Session.token_hash == token_hash))
    ).scalar_one_or_none()

    if session is None or session.revoked_at is not None:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="SESSION_INVALID",
            message="Invalid or revoked session.",
        )

    now = utcnow()
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        from datetime import timezone
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="SESSION_EXPIRED",
            message="Session has expired.",
        )

    user = (await db.execute(select(User).where(User.id == session.user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="USER_INACTIVE",
            message="User account is inactive.",
        )

    role_code: RoleCode | None = None
    permissions: set[PermissionCode] = set()

    if session.institute_id is not None:
        await set_tenant_context(db, session.institute_id)
        inst = (
            await db.execute(select(Institute).where(Institute.id == session.institute_id))
        ).scalar_one_or_none()
        if inst is None or (
            isinstance(inst.notification_preferences, dict)
            and inst.notification_preferences.get("is_active") is False
        ):
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="INSTITUTE_DEACTIVATED",
                message="This institute has been deactivated. Please sign in or sign up with another institute.",
            )

        membership_row = (
            await db.execute(
                select(Membership, Role)
                .join(Role, Membership.role_id == Role.id)
                .where(
                    Membership.institute_id == session.institute_id,
                    Membership.user_id == user.id,
                )
            )
        ).first()

        if membership_row is None or membership_row[0].status != "ACTIVE":
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="MEMBERSHIP_INACTIVE",
                message="Institute membership is not active.",
            )

        membership, role_obj = membership_row
        role_code = RoleCode(role_obj.code)
        permissions = set(DEFAULT_ROLE_PERMISSIONS.get(role_code, set()))

        if role_code == RoleCode.ADMINISTRATOR:
            appt = (
                await db.execute(
                    select(AdminAppointment).where(
                        AdminAppointment.institute_id == session.institute_id,
                        AdminAppointment.appointee_user_id == user.id,
                        AdminAppointment.status == "ACTIVE",
                    )
                )
            ).scalar_one_or_none()
            if appt is None:
                raise AppError(
                    status_code=status.HTTP_403_FORBIDDEN,
                    code="APPOINTMENT_NOT_ACTIVE",
                    message="Administrator appointment is not active or has been revoked.",
                )
            if appt.scoped_permissions:
                scoped = {
                    PermissionCode(p)
                    for p in appt.scoped_permissions
                    if p in {e.value for e in PermissionCode}
                }
                permissions = (permissions & scoped) - OWNER_ONLY_PERMISSIONS

        # Enforce MFA for Owner & Administrator
        if (
            not allow_unverified_mfa
            and role_code in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR)
            and not session.mfa_verified
        ):
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="MFA_REQUIRED",
                message="Multi-factor authentication is required for this role.",
            )

        # Enforce optional additive IP allowlist for Admin/Owner web sessions
        if (
            not allow_unverified_mfa
            and role_code in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR)
            and not session.ip_recovery_verified
        ):
            if inst and inst.ip_allowlist_enabled:
                client_ip = get_client_ip(request)
                if not _ip_in_allowlist(client_ip, inst.ip_allowlist_cidrs):
                    raise AppError(
                        status_code=status.HTTP_403_FORBIDDEN,
                        code="IP_ALLOWLIST_BLOCKED",
                        message="Current network IP is not in the institute allowlist. Complete MFA network recovery to proceed.",
                    )

    return AuthContext(
        user=user,
        session=session,
        institute_id=session.institute_id,
        role=role_code,
        permissions=permissions,
        via_cookie=via_cookie,
    )


async def get_auth_context_allow_unverified_mfa(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    return await get_auth_context(request=request, db=db, allow_unverified_mfa=True)


def require_permissions(*required: PermissionCode):
    async def _checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.institute_id is None or ctx.role is None:
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="NO_INSTITUTE_CONTEXT",
                message="An active institute membership is required.",
            )
        missing = [p.value for p in required if p not in ctx.permissions]
        if missing:
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="INSUFFICIENT_PERMISSIONS",
                message="You do not have permission to perform this action.",
            )
        return ctx

    return _checker


def require_owner():
    async def _owner_checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.role != RoleCode.INSTITUTE_OWNER:
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="OWNER_ONLY",
                message="Only the institute owner can perform this action.",
            )
        return ctx

    return _owner_checker
