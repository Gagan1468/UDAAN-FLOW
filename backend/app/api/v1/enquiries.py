import secrets
import uuid

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_permissions
from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import PermissionCode, RoleCode
from app.core.redis_store import get_redis
from app.models.entities import (
    Admission,
    Course,
    DemoClass,
    Enquiry,
    EnquiryAssignment,
    FollowUp,
    GuardianLink,
    Membership,
    Notification,
    StudentProfile,
)
from app.schemas.domain import (
    AdmissionCreate,
    AdmissionOut,
    DemoClassCreate,
    DemoClassOut,
    EnquiryAssignRequest,
    EnquiryCreate,
    EnquiryOut,
    EnquiryStatusRequest,
    EnquiryUpdate,
    FollowUpCreate,
    FollowUpOut,
)

router = APIRouter(tags=["Enquiries & Admissions"])


async def _get_linked_student_user_ids(db: AsyncSession, institute_id: uuid.UUID, guardian_user_id: uuid.UUID) -> set[uuid.UUID]:
    rows = (
        await db.execute(
            select(StudentProfile.user_id)
            .join(GuardianLink, GuardianLink.student_profile_id == StudentProfile.id)
            .where(
                GuardianLink.institute_id == institute_id,
                GuardianLink.guardian_user_id == guardian_user_id,
                GuardianLink.verification_status == "VERIFIED",
            )
        )
    ).all()
    return {r[0] for r in rows}


async def _assert_enquiry_access(db: AsyncSession, ctx: AuthContext, enquiry: Enquiry) -> None:
    if enquiry.institute_id != ctx.institute_id:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
    if ctx.role in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR):
        return
    if ctx.role == RoleCode.ADMISSION_STAFF:
        if enquiry.assigned_staff_id != ctx.user.id:
            raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="ENQUIRY_NOT_ASSIGNED", message="Access denied to unassigned enquiry.")
        return
    if ctx.role == RoleCode.STUDENT:
        if enquiry.student_user_id != ctx.user.id:
            raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Cannot access another student's enquiry.")
        return
    if ctx.role == RoleCode.PARENT_GUARDIAN:
        linked_ids = await _get_linked_student_user_ids(db, ctx.institute_id, ctx.user.id)
        if enquiry.student_user_id not in linked_ids:
            raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Cannot access unlinked student's enquiry.")
        return
    raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Access denied.")


@router.post("/enquiries", response_model=EnquiryOut, status_code=status.HTTP_201_CREATED)
async def create_enquiry(
    payload: EnquiryCreate,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_CREATE)),
    db: AsyncSession = Depends(get_db),
):
    if idempotency_key:
        redis = get_redis()
        idem_cache_key = f"idem:enquiry:{ctx.institute_id}:{ctx.user.id}:{idempotency_key}"
        existing_id = await redis.get(idem_cache_key)
        if existing_id:
            existing = (
                await db.execute(
                    select(Enquiry).where(Enquiry.id == uuid.UUID(existing_id), Enquiry.institute_id == ctx.institute_id)
                )
            ).scalar_one_or_none()
            if existing:
                return existing

    # Never trust client-supplied institute_id; always use authenticated ctx.institute_id
    if payload.course_id is not None:
        course = (
            await db.execute(select(Course).where(Course.id == payload.course_id, Course.institute_id == ctx.institute_id))
        ).scalar_one_or_none()
        if course is None:
            raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="COURSE_NOT_FOUND", message="Course not found in institute.")

    student_user_id = ctx.user.id if ctx.role == RoleCode.STUDENT else None
    enquiry = Enquiry(
        institute_id=ctx.institute_id,
        student_user_id=student_user_id,
        course_id=payload.course_id,
        student_name=payload.student_name.strip(),
        contact_phone=payload.contact_phone.strip(),
        contact_email=str(payload.contact_email).lower() if payload.contact_email else None,
        guardian_contact=payload.guardian_contact.strip() if payload.guardian_contact else None,
        source=payload.source,
        status="NEW",
        notes=payload.notes.strip(),
        next_follow_up_date=payload.next_follow_up_date,
    )
    db.add(enquiry)
    await db.flush()

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ENQUIRY_CREATED",
        resource_type="enquiry",
        resource_id=enquiry.id,
        after_state={"status": enquiry.status, "source": enquiry.source},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(enquiry)

    if idempotency_key:
        redis = get_redis()
        await redis.set(f"idem:enquiry:{ctx.institute_id}:{ctx.user.id}:{idempotency_key}", str(enquiry.id), ex=600)

    return enquiry


@router.get("/enquiries", response_model=list[EnquiryOut])
async def list_enquiries(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    stmt = select(Enquiry).where(Enquiry.institute_id == ctx.institute_id)

    if ctx.role == RoleCode.ADMISSION_STAFF:
        stmt = stmt.where(Enquiry.assigned_staff_id == ctx.user.id)
    elif ctx.role == RoleCode.STUDENT:
        stmt = stmt.where(Enquiry.student_user_id == ctx.user.id)
    elif ctx.role == RoleCode.PARENT_GUARDIAN:
        linked = await _get_linked_student_user_ids(db, ctx.institute_id, ctx.user.id)
        if not linked:
            return []
        stmt = stmt.where(Enquiry.student_user_id.in_(linked))
    elif ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR):
        return []

    if status_filter:
        stmt = stmt.where(Enquiry.status == status_filter)
    if search:
        stmt = stmt.where(Enquiry.student_name.ilike(f"%{search.strip()}%"))

    rows = (
        await db.execute(stmt.order_by(Enquiry.created_at.desc()).limit(limit).offset(offset))
    ).scalars().all()
    return list(rows)


@router.get("/enquiries/{enquiry_id}", response_model=EnquiryOut)
async def get_enquiry(
    enquiry_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
    await _assert_enquiry_access(db, ctx, enquiry)
    return enquiry


@router.patch("/enquiries/{enquiry_id}", response_model=EnquiryOut)
async def update_enquiry(
    enquiry_id: uuid.UUID,
    payload: EnquiryUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_UPDATE)),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
    await _assert_enquiry_access(db, ctx, enquiry)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(enquiry, field, value)

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ENQUIRY_UPDATED",
        resource_type="enquiry",
        resource_id=enquiry.id,
        after_state=payload.model_dump(exclude_unset=True, mode="json"),
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(enquiry)
    return enquiry


@router.post("/enquiries/{enquiry_id}/assign", response_model=EnquiryOut)
async def assign_enquiry(
    enquiry_id: uuid.UUID,
    payload: EnquiryAssignRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_ASSIGN)),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")

    staff_member = (
        await db.execute(
            select(Membership).where(
                Membership.institute_id == ctx.institute_id,
                Membership.user_id == payload.staff_user_id,
                Membership.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    if staff_member is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="STAFF_NOT_FOUND", message="Staff member not found in institute.")

    prev_status = enquiry.status
    enquiry.assigned_staff_id = payload.staff_user_id
    if enquiry.status == "NEW":
        enquiry.status = "ASSIGNED"

    db.add(
        EnquiryAssignment(
            institute_id=ctx.institute_id,
            enquiry_id=enquiry.id,
            assigned_to_user_id=payload.staff_user_id,
            assigned_by_user_id=ctx.user.id,
        )
    )
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ENQUIRY_ASSIGNED",
        resource_type="enquiry",
        resource_id=enquiry.id,
        before_state={"status": prev_status},
        after_state={"assigned_staff_id": str(payload.staff_user_id), "status": enquiry.status},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(enquiry)
    return enquiry


@router.post("/enquiries/{enquiry_id}/status", response_model=EnquiryOut)
async def update_enquiry_status(
    enquiry_id: uuid.UUID,
    payload: EnquiryStatusRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_UPDATE)),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
    await _assert_enquiry_access(db, ctx, enquiry)

    prev_status = enquiry.status
    enquiry.status = payload.status
    if enquiry.student_user_id:
        db.add(
            Notification(
                institute_id=ctx.institute_id,
                user_id=enquiry.student_user_id,
                category="ENQUIRY_UPDATE",
                title="Admission Enquiry Updated",
                body_safe=f"Your enquiry status is now {payload.status}. Open Udaan Flow for details.",
            )
        )
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ENQUIRY_STATUS_CHANGED",
        resource_type="enquiry",
        resource_id=enquiry.id,
        before_state={"status": prev_status},
        after_state={"status": payload.status, "reason": payload.reason},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(enquiry)
    return enquiry


@router.post("/follow-ups", response_model=FollowUpOut, status_code=status.HTTP_201_CREATED)
async def create_follow_up(
    payload: FollowUpCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.FOLLOWUP_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == payload.enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
    await _assert_enquiry_access(db, ctx, enquiry)

    fu = FollowUp(
        institute_id=ctx.institute_id,
        enquiry_id=enquiry.id,
        staff_user_id=ctx.user.id,
        channel=payload.channel,
        summary=payload.summary.strip(),
        outcome=payload.outcome,
        next_follow_up_date=payload.next_follow_up_date,
    )
    db.add(fu)
    if payload.next_follow_up_date:
        enquiry.next_follow_up_date = payload.next_follow_up_date
    if enquiry.status in ("NEW", "ASSIGNED"):
        enquiry.status = "FOLLOW_UP"

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="FOLLOW_UP_CREATED",
        resource_type="follow_up",
        resource_id=enquiry.id,
        after_state={"outcome": payload.outcome},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(fu)
    return fu


@router.get("/follow-ups", response_model=list[FollowUpOut])
async def list_follow_ups(
    enquiry_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.FOLLOWUP_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(FollowUp).where(FollowUp.institute_id == ctx.institute_id)
    if enquiry_id:
        stmt = stmt.where(FollowUp.enquiry_id == enquiry_id)
    if ctx.role == RoleCode.ADMISSION_STAFF:
        stmt = stmt.where(FollowUp.staff_user_id == ctx.user.id)
    return list((await db.execute(stmt.order_by(FollowUp.created_at.desc()).limit(100))).scalars().all())


@router.post("/demo-classes", response_model=DemoClassOut, status_code=status.HTTP_201_CREATED)
async def schedule_demo_class(
    payload: DemoClassCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.DEMO_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    if payload.enquiry_id:
        enq = (
            await db.execute(select(Enquiry).where(Enquiry.id == payload.enquiry_id, Enquiry.institute_id == ctx.institute_id))
        ).scalar_one_or_none()
        if enq is None:
            raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")
        enq.status = "DEMO_SCHEDULED"
        if enq.student_user_id:
            db.add(
                Notification(
                    institute_id=ctx.institute_id,
                    user_id=enq.student_user_id,
                    category="DEMO_CLASS",
                    title="Demo Class Scheduled",
                    body_safe="A demo class has been scheduled for you. Open Udaan Flow to view timing.",
                )
            )

    demo = DemoClass(
        institute_id=ctx.institute_id,
        course_id=payload.course_id,
        enquiry_id=payload.enquiry_id,
        title=payload.title.strip(),
        scheduled_at=payload.scheduled_at,
        mode=payload.mode,
    )
    db.add(demo)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="DEMO_CLASS_SCHEDULED",
        resource_type="demo_class",
        resource_id=demo.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(demo)
    return demo


@router.get("/demo-classes", response_model=list[DemoClassOut])
async def list_demo_classes(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    stmt = select(DemoClass).where(DemoClass.institute_id == ctx.institute_id)
    if ctx.role == RoleCode.STUDENT:
        student_enq_ids = select(Enquiry.id).where(
            Enquiry.institute_id == ctx.institute_id,
            Enquiry.student_user_id == ctx.user.id,
        )
        stmt = stmt.where(DemoClass.enquiry_id.in_(student_enq_ids))
    return list((await db.execute(stmt.order_by(DemoClass.scheduled_at.asc()).limit(100))).scalars().all())


@router.post("/admissions", response_model=AdmissionOut, status_code=status.HTTP_201_CREATED)
async def finalize_admission(
    payload: AdmissionCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ADMISSION_APPROVE)),
    db: AsyncSession = Depends(get_db),
):
    enquiry = (
        await db.execute(select(Enquiry).where(Enquiry.id == payload.enquiry_id, Enquiry.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if enquiry is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ENQUIRY_NOT_FOUND", message="Enquiry not found.")

    admission = Admission(
        institute_id=ctx.institute_id,
        enquiry_id=enquiry.id,
        approved_by_user_id=ctx.user.id,
        admission_number=f"UF-{secrets.token_hex(4).upper()}",
        status="ADMITTED",
    )
    enquiry.status = "ADMITTED"
    db.add(admission)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ADMISSION_APPROVED",
        resource_type="admission",
        resource_id=admission.id,
        after_state={"admission_number": admission.admission_number},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(admission)
    return admission


@router.get("/dashboard/summary")
async def dashboard_summary(
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ENQUIRY_READ_ALL)),
    db: AsyncSession = Depends(get_db),
):
    total = (
        await db.execute(select(func.count(Enquiry.id)).where(Enquiry.institute_id == ctx.institute_id))
    ).scalar_one()
    new_count = (
        await db.execute(
            select(func.count(Enquiry.id)).where(Enquiry.institute_id == ctx.institute_id, Enquiry.status == "NEW")
        )
    ).scalar_one()
    follow_up_count = (
        await db.execute(
            select(func.count(Enquiry.id)).where(
                Enquiry.institute_id == ctx.institute_id, Enquiry.status.in_(["ASSIGNED", "CONTACTED", "FOLLOW_UP"])
            )
        )
    ).scalar_one()
    demo_count = (
        await db.execute(
            select(func.count(DemoClass.id)).where(
                DemoClass.institute_id == ctx.institute_id, DemoClass.status == "SCHEDULED"
            )
        )
    ).scalar_one()
    admitted_count = (
        await db.execute(
            select(func.count(Enquiry.id)).where(Enquiry.institute_id == ctx.institute_id, Enquiry.status == "ADMITTED")
        )
    ).scalar_one()
    return {
        "total_enquiries": total,
        "new_enquiries": new_count,
        "follow_ups_due": follow_up_count,
        "demo_classes_scheduled": demo_count,
        "admissions_completed": admitted_count,
    }
