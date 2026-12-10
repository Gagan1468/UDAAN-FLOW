import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_permissions
from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import PermissionCode
from app.core.security import utcnow
from app.models.entities import ConsentRecord, GuardianLink, Notification, StudentProfile, User
from app.schemas.domain import ConsentRecordCreate, GuardianLinkRequest, PrivacyRequestCreate

router = APIRouter(tags=["Privacy, Guardians & Notifications"])


@router.post("/guardians/link", status_code=status.HTTP_201_CREATED)
async def request_guardian_link(
    payload: GuardianLinkRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.GUARDIAN_LINK_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    student_user = (
        await db.execute(select(User).where(User.email == payload.student_email.lower()))
    ).scalar_one_or_none()
    if student_user is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="STUDENT_NOT_FOUND", message="Student account not found.")

    profile = (
        await db.execute(
            select(StudentProfile).where(
                StudentProfile.institute_id == ctx.institute_id,
                StudentProfile.user_id == student_user.id,
            )
        )
    ).scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(institute_id=ctx.institute_id, user_id=student_user.id)
        db.add(profile)
        await db.flush()

    link = GuardianLink(
        institute_id=ctx.institute_id,
        student_profile_id=profile.id,
        guardian_user_id=ctx.user.id,
        relationship_type=payload.relationship_type,
        verification_status="PENDING",
    )
    db.add(link)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="GUARDIAN_LINK_REQUESTED",
        resource_type="guardian_link",
        resource_id=link.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(link.id), "verification_status": link.verification_status}


@router.get("/guardians/links")
async def list_guardian_links(
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_READ_ALL)),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(GuardianLink, User, StudentProfile)
            .join(User, User.id == GuardianLink.guardian_user_id)
            .join(StudentProfile, StudentProfile.id == GuardianLink.student_profile_id)
            .where(GuardianLink.institute_id == ctx.institute_id)
            .order_by(GuardianLink.created_at.desc())
        )
    ).all()
    results = []
    for link, guardian, profile in rows:
        student = (await db.execute(select(User).where(User.id == profile.user_id))).scalar_one_or_none()
        results.append(
            {
                "id": str(link.id),
                "guardian_name": guardian.full_name,
                "guardian_email": guardian.email,
                "student_name": student.full_name if student else "Student",
                "student_email": student.email if student else "",
                "relationship": link.relationship,
                "verification_status": link.verification_status,
                "created_at": link.created_at.isoformat(),
            }
        )
    return results


@router.post("/guardians/{link_id}/verify")
async def verify_guardian_link(
    link_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_UPDATE)),
    db: AsyncSession = Depends(get_db),
):
    link = (
        await db.execute(
            select(GuardianLink).where(GuardianLink.id == link_id, GuardianLink.institute_id == ctx.institute_id)
        )
    ).scalar_one_or_none()
    if link is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="LINK_NOT_FOUND", message="Guardian link not found.")
    link.verification_status = "VERIFIED"
    link.verified_at = utcnow()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="GUARDIAN_LINK_VERIFIED",
        resource_type="guardian_link",
        resource_id=link.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(link.id), "verification_status": "VERIFIED"}


@router.post("/privacy/consent", status_code=status.HTTP_201_CREATED)
async def record_consent(
    payload: ConsentRecordCreate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")

    record = ConsentRecord(
        institute_id=ctx.institute_id,
        user_id=ctx.user.id,
        subject_student_id=payload.subject_student_id,
        purpose_code=payload.purpose_code,
        granted=payload.granted,
        policy_version=payload.policy_version,
    )
    db.add(record)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="CONSENT_RECORDED",
        resource_type="consent_record",
        resource_id=record.id,
        after_state={"purpose_code": payload.purpose_code, "granted": payload.granted},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(record.id), "purpose_code": record.purpose_code, "granted": record.granted}


@router.get("/privacy/consent")
async def list_my_consents(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(ConsentRecord)
            .where(ConsentRecord.user_id == ctx.user.id)
            .order_by(ConsentRecord.recorded_at.desc())
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "purpose_code": r.purpose_code,
            "granted": r.granted,
            "policy_version": r.policy_version,
            "recorded_at": r.recorded_at,
        }
        for r in rows
    ]


@router.post("/privacy/requests", status_code=status.HTTP_202_ACCEPTED)
async def submit_privacy_request(
    payload: PrivacyRequestCreate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action=f"PRIVACY_{payload.request_type}_REQUESTED",
        resource_type="user",
        resource_id=ctx.user.id,
        after_state={"details": payload.details[:200]},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"status": "RECEIVED", "request_type": payload.request_type}


@router.get("/notifications")
async def list_notifications(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.user_id == ctx.user.id)
            .order_by(Notification.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    return [
        {
            "id": str(n.id),
            "category": n.category,
            "title": n.title,
            "body": n.body_safe,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    notif = (
        await db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == ctx.user.id)
        )
    ).scalar_one_or_none()
    if notif is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="NOTIFICATION_NOT_FOUND", message="Notification not found.")
    notif.is_read = True
    await db.commit()
    return {"id": str(notif.id), "is_read": True}
