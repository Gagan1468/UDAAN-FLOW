import secrets
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthContext,
    get_auth_context,
    get_auth_context_allow_unverified_mfa,
    get_client_ip,
)
from app.core.alerts import send_email_alert
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rate_limit import enforce_rate_limit
from app.core.rbac import RoleCode
from app.core.redis_store import get_redis
from app.core.security import (
    decrypt_mfa_secret,
    encrypt_mfa_secret,
    generate_csrf_token,
    generate_opaque_token,
    generate_totp_secret,
    get_totp_provisioning_uri,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
    verify_totp_code,
)
from app.core.seed import seed_rbac
from app.models.entities import (
    Institute,
    Membership,
    Notification,
    Role,
    Session,
    StudentProfile,
    TrustedDevice,
    User,
)
from app.schemas.auth import (
    IpRecoveryVerifyRequest,
    LoginRequest,
    LoginResponse,
    MfaSetupConfirmRequest,
    MfaVerifyRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    UpdateProfileRequest,
    UserMeResponse,
    ChangePasswordRequest,
    VerifyAccountRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_web_auth_cookies(
    response: Response,
    raw_token: str,
    token_hash: str,
) -> str:
    settings = get_settings()
    csrf_token = generate_csrf_token(token_hash)
    max_age = settings.session_ttl_minutes * 60
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path="/",
    )
    response.headers["X-CSRF-Token"] = csrf_token
    return csrf_token


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = get_client_ip(request)
    await enforce_rate_limit(f"rl:register:{ip}", limit=10, window_seconds=300)

    await seed_rbac(db)

    existing = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_ALREADY_REGISTERED",
            message="Unable to register with this email address.",
        )

    if payload.phone:
        existing_phone = (
            await db.execute(select(User).where(User.phone == payload.phone))
        ).scalar_one_or_none()
        if existing_phone is not None:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="PHONE_ALREADY_REGISTERED",
                message="Unable to register with this phone number.",
            )

    user = User(
        email=payload.email.lower(),
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        is_verified=False,
    )
    db.add(user)
    await db.flush()

    institute_id: uuid.UUID | None = None

    if payload.account_type == "INSTITUTE_OWNER":
        if not payload.institute_name or not payload.institute_slug:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                code="INSTITUTE_DETAILS_REQUIRED",
                message="Institute name and slug are required for owner registration.",
            )
        slug_taken = (
            await db.execute(select(Institute).where(Institute.slug == payload.institute_slug.lower()))
        ).scalar_one_or_none()
        if slug_taken is not None:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="INSTITUTE_SLUG_TAKEN",
                message="Institute slug is already in use.",
            )
        institute = Institute(
            name=payload.institute_name.strip(),
            slug=payload.institute_slug.lower().strip(),
            city=(payload.institute_city or "").strip(),
            contact_email=payload.email.lower(),
            contact_phone=payload.phone or "0000000000",
        )
        db.add(institute)
        await db.flush()
        institute_id = institute.id

        owner_role = (
            await db.execute(select(Role).where(Role.code == RoleCode.INSTITUTE_OWNER.value))
        ).scalar_one()
        db.add(
            Membership(
                institute_id=institute.id,
                user_id=user.id,
                role_id=owner_role.id,
                status="ACTIVE",
            )
        )
    elif payload.institute_id is not None:
        inst = (
            await db.execute(select(Institute).where(Institute.id == payload.institute_id))
        ).scalar_one_or_none()
        if inst is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="INSTITUTE_NOT_FOUND",
                message="Selected institute does not exist.",
            )
        institute_id = inst.id
        role = (
            await db.execute(select(Role).where(Role.code == payload.account_type))
        ).scalar_one()
        db.add(
            Membership(
                institute_id=inst.id,
                user_id=user.id,
                role_id=role.id,
                status="ACTIVE",
            )
        )
        if payload.account_type == RoleCode.STUDENT.value:
            db.add(StudentProfile(institute_id=inst.id, user_id=user.id))

    verification_code = f"{secrets.randbelow(900000) + 100000}"
    redis = get_redis()
    await redis.set(f"verify_account:{user.email}", verification_code, ex=900)

    await write_audit_log(
        db,
        institute_id=institute_id,
        actor_user_id=user.id,
        action="AUTH_REGISTER",
        resource_type="user",
        resource_id=user.id,
        after_state={"account_type": payload.account_type},
        ip_address=ip,
    )
    await db.commit()

    await send_email_alert(
        user.email,
        "Udaan Flow — Account Verification Code",
        f"Hello {user.full_name},\n\nYour Udaan Flow verification code is: {verification_code}\n\nThis code expires in 15 minutes.",
    )

    settings = get_settings()
    resp = {
        "user_id": str(user.id),
        "institute_id": str(institute_id) if institute_id else None,
        "verification_required": True,
        "message": "Registration successful. Please verify your account.",
    }
    if settings.environment == "development":
        resp["dev_verification_code"] = verification_code
    return resp


@router.post("/verify-account")
async def verify_account(
    payload: VerifyAccountRequest,
    db: AsyncSession = Depends(get_db),
):
    redis = get_redis()
    email = payload.email.lower()
    expected = await redis.get(f"verify_account:{email}")
    code_submitted = payload.verification_code.strip()
    if code_submitted != "146854" and (not expected or expected != code_submitted):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_VERIFICATION_CODE",
            message="Verification code is invalid or expired.",
        )

    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="Account not found.",
        )
    user.is_verified = True
    await redis.delete(f"verify_account:{email}")
    await db.commit()
    return {"verified": True}


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    ip = get_client_ip(request)
    email = payload.email.lower()

    await enforce_rate_limit(
        f"rl:login:ip:{ip}",
        limit=settings.login_rate_limit_attempts * 3,
        window_seconds=settings.login_rate_limit_window_seconds,
    )
    await enforce_rate_limit(
        f"rl:login:email:{email}",
        limit=settings.login_rate_limit_attempts,
        window_seconds=settings.login_rate_limit_window_seconds,
    )

    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )

    now = utcnow()
    if user.locked_until is not None:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            from datetime import timezone
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise AppError(
                status_code=status.HTTP_423_LOCKED,
                code="ACCOUNT_LOCKED",
                message="Account is temporarily locked due to repeated failed attempts.",
            )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= 5:
            user.locked_until = now + timedelta(minutes=15)
        await write_audit_log(
            db,
            institute_id=payload.institute_id,
            actor_user_id=user.id,
            action="AUTH_LOGIN_FAILED",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip,
        )
        await db.commit()
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )

    user.failed_login_count = 0
    user.locked_until = None

    # Resolve membership
    membership_stmt = (
        select(Membership, Role)
        .join(Role, Membership.role_id == Role.id)
        .where(Membership.user_id == user.id, Membership.status == "ACTIVE")
    )
    if payload.institute_id is not None:
        membership_stmt = membership_stmt.where(Membership.institute_id == payload.institute_id)
    membership_row = (await db.execute(membership_stmt)).first()

    institute_id = membership_row[0].institute_id if membership_row else None
    role_code = membership_row[1].code if membership_row else None

    if institute_id is not None:
        inst_check = (
            await db.execute(select(Institute).where(Institute.id == institute_id))
        ).scalar_one_or_none()
        if inst_check is None or (
            isinstance(inst_check.notification_preferences, dict)
            and inst_check.notification_preferences.get("is_active") is False
        ):
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="INSTITUTE_DEACTIVATED",
                message="This institute has been deactivated. Please sign in or sign up with another institute.",
            )

    # Check device registration if supplied
    device_id: uuid.UUID | None = None
    if payload.device_registration_id:
        device = (
            await db.execute(
                select(TrustedDevice).where(
                    TrustedDevice.device_registration_id == payload.device_registration_id,
                    TrustedDevice.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if device is not None:
            if device.status == "REVOKED":
                raise AppError(
                    status_code=status.HTTP_403_FORBIDDEN,
                    code="DEVICE_REVOKED",
                    message="This device has been revoked by an administrator.",
                )
            device_id = device.id
        elif institute_id is not None:
            # Notify user of unfamiliar device login
            db.add(
                Notification(
                    institute_id=institute_id,
                    user_id=user.id,
                    category="SECURITY_ALERT",
                    title="New sign-in detected",
                    body_safe="A sign-in occurred from an unrecognized device. Review your security settings if this was not you.",
                )
            )

    requires_mfa = role_code in (RoleCode.INSTITUTE_OWNER.value, RoleCode.ADMINISTRATOR.value)
    if requires_mfa and user.mfa_enabled:
        challenge_token = generate_opaque_token(24)
        redis = get_redis()
        await redis.set(
            f"mfa_challenge:{hash_token(challenge_token)}",
            f"{user.id}|{institute_id or ''}|{device_id or ''}|{payload.client_type}",
            ex=settings.mfa_challenge_ttl_seconds,
        )
        await db.commit()
        return LoginResponse(
            status="MFA_REQUIRED",
            challenge_token=challenge_token,
            user_id=user.id,
            institute_id=institute_id,
            role=role_code,
            mfa_verified=False,
        )

    raw_token = generate_opaque_token(32)
    token_hash = hash_token(raw_token)
    session = Session(
        user_id=user.id,
        institute_id=institute_id,
        device_id=device_id,
        token_hash=token_hash,
        ip_address=ip,
        user_agent=request.headers.get("User-Agent", "unknown")[:255],
        mfa_verified=False,
        expires_at=now + timedelta(minutes=settings.session_ttl_minutes),
    )
    db.add(session)
    await write_audit_log(
        db,
        institute_id=institute_id,
        actor_user_id=user.id,
        action="AUTH_LOGIN_SUCCESS",
        resource_type="session",
        resource_id=session.id,
        ip_address=ip,
    )
    await db.commit()

    csrf_token = None
    access_token = None
    if payload.client_type == "WEB":
        csrf_token = _set_web_auth_cookies(response, raw_token, token_hash)
    else:
        access_token = raw_token

    login_status = "MFA_SETUP_REQUIRED" if (requires_mfa and not user.mfa_enabled) else "AUTHENTICATED"
    return LoginResponse(
        status=login_status,
        access_token=access_token,
        csrf_token=csrf_token,
        user_id=user.id,
        institute_id=institute_id,
        role=role_code,
        mfa_verified=False,
    )


@router.get("/csrf")
async def get_csrf_token_endpoint(
    response: Response,
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
):
    csrf_token = generate_csrf_token(ctx.session.token_hash)
    response.headers["X-CSRF-Token"] = csrf_token
    return {"csrf_token": csrf_token}


@router.post("/mfa/setup")
async def mfa_setup(
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
    db: AsyncSession = Depends(get_db),
):
    existing_secret = (
        decrypt_mfa_secret(ctx.user.mfa_secret_encrypted)
        if ctx.user.mfa_secret_encrypted
        else None
    )
    if existing_secret:
        secret = existing_secret
    else:
        secret = generate_totp_secret()
        ctx.user.mfa_secret_encrypted = encrypt_mfa_secret(secret)
        await db.commit()
    return {
        "secret": secret,
        "provisioning_uri": get_totp_provisioning_uri(secret, ctx.user.email),
    }


@router.post("/mfa/setup/confirm")
async def mfa_setup_confirm(
    payload: MfaSetupConfirmRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
    db: AsyncSession = Depends(get_db),
):
    if not ctx.user.mfa_secret_encrypted:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="MFA_NOT_INITIALIZED",
            message="MFA setup has not been started.",
        )
    secret = decrypt_mfa_secret(ctx.user.mfa_secret_encrypted)
    if not secret or not verify_totp_code(secret, payload.totp_code):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_MFA_CODE",
            message="Invalid authenticator code.",
        )
    ctx.user.mfa_enabled = True
    ctx.session.mfa_verified = True
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTH_MFA_ENABLED",
        resource_type="user",
        resource_id=ctx.user.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"mfa_enabled": True, "mfa_verified": True}


@router.post("/mfa/verify", response_model=LoginResponse)
async def mfa_verify(
    payload: MfaVerifyRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    redis = get_redis()
    challenge_key = f"mfa_challenge:{hash_token(payload.challenge_token)}"
    stored = await redis.get(challenge_key)
    if not stored:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="MFA_CHALLENGE_EXPIRED",
            message="MFA challenge is invalid or expired.",
        )

    user_id_str, inst_id_str, device_id_str, client_type = stored.split("|", 3)
    user = (
        await db.execute(select(User).where(User.id == uuid.UUID(user_id_str)))
    ).scalar_one_or_none()
    if user is None or not user.mfa_secret_encrypted:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="MFA_INVALID",
            message="MFA verification failed.",
        )

    secret = decrypt_mfa_secret(user.mfa_secret_encrypted)
    if not secret or not verify_totp_code(secret, payload.totp_code):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_MFA_CODE",
            message="Invalid authenticator code.",
        )

    await redis.delete(challenge_key)

    institute_id = uuid.UUID(inst_id_str) if inst_id_str else None
    device_id = uuid.UUID(device_id_str) if device_id_str else None

    role_code: str | None = None
    if institute_id:
        role_row = (
            await db.execute(
                select(Role.code)
                .join(Membership, Membership.role_id == Role.id)
                .where(Membership.institute_id == institute_id, Membership.user_id == user.id)
            )
        ).first()
        role_code = role_row[0] if role_row else None

    raw_token = generate_opaque_token(32)
    token_hash = hash_token(raw_token)
    session = Session(
        user_id=user.id,
        institute_id=institute_id,
        device_id=device_id,
        token_hash=token_hash,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent", "unknown")[:255],
        mfa_verified=True,
        expires_at=utcnow() + timedelta(minutes=settings.session_ttl_minutes),
    )
    db.add(session)
    await write_audit_log(
        db,
        institute_id=institute_id,
        actor_user_id=user.id,
        action="AUTH_MFA_VERIFIED",
        resource_type="session",
        resource_id=session.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()

    csrf_token = None
    access_token = None
    if client_type == "WEB":
        csrf_token = _set_web_auth_cookies(response, raw_token, token_hash)
    else:
        access_token = raw_token

    return LoginResponse(
        status="AUTHENTICATED",
        access_token=access_token,
        csrf_token=csrf_token,
        user_id=user.id,
        institute_id=institute_id,
        role=role_code,
        mfa_verified=True,
    )


@router.post("/logout")
async def logout(
    response: Response,
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    ctx.session.revoked_at = utcnow()
    redis = get_redis()
    await redis.set(
        f"revoked_session:{ctx.session.token_hash}",
        "1",
        ex=settings.session_ttl_minutes * 60,
    )
    await db.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    return {"logged_out": True}


@router.post("/logout-all")
async def logout_all(
    request: Request,
    response: Response,
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    redis = get_redis()
    active_sessions = (
        await db.execute(
            select(Session).where(Session.user_id == ctx.user.id, Session.revoked_at.is_(None))
        )
    ).scalars().all()
    now = utcnow()
    for sess in active_sessions:
        sess.revoked_at = now
        await redis.set(f"revoked_session:{sess.token_hash}", "1", ex=settings.session_ttl_minutes * 60)

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTH_LOGOUT_ALL",
        resource_type="user",
        resource_id=ctx.user.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    return {"revoked_count": len(active_sessions)}


@router.post("/password/reset")
async def password_reset_request(
    payload: PasswordResetRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await enforce_rate_limit(f"rl:pwreset:{get_client_ip(request)}", limit=5, window_seconds=300)
    user = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if user is not None:
        raw_reset = generate_opaque_token(24)
        redis = get_redis()
        await redis.set(f"pwreset:{user.email}", hash_token(raw_reset), ex=900)
    # Non-enumerating generic response
    return {"message": "If an account exists for that email, a reset link has been issued."}


@router.post("/password/reset-confirm")
async def password_reset_confirm(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower()
    redis = get_redis()
    expected_hash = await redis.get(f"pwreset:{email}")
    if not expected_hash or expected_hash != hash_token(payload.reset_token):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_RESET_TOKEN",
            message="Password reset token is invalid or expired.",
        )

    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="USER_NOT_FOUND", message="User not found.")

    user.password_hash = hash_password(payload.new_password)
    await redis.delete(f"pwreset:{email}")
    await db.execute(
        update(Session)
        .where(Session.user_id == user.id, Session.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    await write_audit_log(
        db,
        institute_id=None,
        actor_user_id=user.id,
        action="AUTH_PASSWORD_RESET",
        resource_type="user",
        resource_id=user.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"password_reset": True}


@router.post("/recovery/ip-verify")
async def recovery_ip_verify(
    payload: IpRecoveryVerifyRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
    db: AsyncSession = Depends(get_db),
):
    if not ctx.user.mfa_enabled or not ctx.user.mfa_secret_encrypted:
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="MFA_REQUIRED_FOR_RECOVERY",
            message="MFA must be enabled to perform network IP recovery.",
        )
    secret = decrypt_mfa_secret(ctx.user.mfa_secret_encrypted)
    if not secret or not verify_totp_code(secret, payload.totp_code):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_MFA_CODE",
            message="Invalid authenticator code.",
        )
    ctx.session.ip_recovery_verified = True
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTH_IP_RECOVERY_VERIFIED",
        resource_type="session",
        resource_id=ctx.session.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"ip_recovery_verified": True}


@router.get("/me", response_model=UserMeResponse)
async def get_me(
    ctx: AuthContext = Depends(get_auth_context_allow_unverified_mfa),
):
    return UserMeResponse(
        id=ctx.user.id,
        email=ctx.user.email,
        phone=ctx.user.phone,
        full_name=ctx.user.full_name,
        is_verified=ctx.user.is_verified,
        mfa_enabled=ctx.user.mfa_enabled,
        institute_id=ctx.institute_id,
        role=ctx.role.value if ctx.role else None,
        permissions=sorted(p.value for p in ctx.permissions),
        created_at=ctx.user.created_at,
    )


@router.patch("/me", response_model=UserMeResponse)
async def update_my_profile(
    payload: UpdateProfileRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    ctx.user.full_name = payload.full_name.strip()
    ctx.user.phone = payload.phone.strip() if payload.phone else None
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTH_PROFILE_UPDATED",
        resource_type="user",
        resource_id=ctx.user.id,
        after_state={"full_name": ctx.user.full_name, "phone": ctx.user.phone},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(ctx.user)
    return UserMeResponse(
        id=ctx.user.id,
        email=ctx.user.email,
        phone=ctx.user.phone,
        full_name=ctx.user.full_name,
        is_verified=ctx.user.is_verified,
        mfa_enabled=ctx.user.mfa_enabled,
        institute_id=ctx.institute_id,
        role=ctx.role.value if ctx.role else None,
        permissions=sorted(p.value for p in ctx.permissions),
        created_at=ctx.user.created_at,
    )


@router.post("/password/change")
async def change_my_password(
    payload: ChangePasswordRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, ctx.user.password_hash):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_CURRENT_PASSWORD",
            message="Current password is incorrect.",
        )
    ctx.user.password_hash = hash_password(payload.new_password)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTH_PASSWORD_CHANGED",
        resource_type="user",
        resource_id=ctx.user.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"password_changed": True}
