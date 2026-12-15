import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_owner, require_permissions
from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import PermissionCode
from app.models.entities import Course, Institute
from app.schemas.domain import CourseCreate, CourseOut, CourseUpdate, InstituteOut, InstituteUpdate

router = APIRouter(tags=["Institutes & Courses"])

DEFAULT_INSTITUTE_UI = {
    "brand_title": "",
    "welcome_banner": "",
    "accent_hex": "#2563EB",
    "hero_badge": "",
    "custom_notice": "",
    "custom_cta_label": "",
    "custom_cta_url": "",
    "show_courses": True,
    "show_demos": True,
    "show_autopay": True,
}


def extract_institute_ui(inst: Institute) -> dict:
    prefs = inst.notification_preferences if isinstance(inst.notification_preferences, dict) else {}
    saved = prefs.get("ui_config") if isinstance(prefs.get("ui_config"), dict) else {}
    merged = dict(DEFAULT_INSTITUTE_UI)
    for k, v in saved.items():
        if k in merged:
            merged[k] = v
    return merged


@router.get("/institutes/my-ui")
async def get_my_institute_ui(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    """Return custom UI config strictly for the logged-in user's registered institute."""
    inst = (await db.execute(select(Institute).where(Institute.id == ctx.institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")
    ui = extract_institute_ui(inst)
    return {
        "institute_id": str(inst.id),
        "institute_name": inst.name,
        "institute_slug": inst.slug,
        **ui,
    }


@router.get("/institutes/discover")
async def discover_institutes(
    city: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(
        Institute.id,
        Institute.name,
        Institute.slug,
        Institute.city,
        Institute.contact_phone,
        Institute.notification_preferences,
    )
    if city:
        stmt = stmt.where(Institute.city.ilike(f"%{city.strip()}%"))
    rows = (await db.execute(stmt.limit(50))).all()
    return [
        {
            "id": str(r.id),
            "name": r.name,
            "slug": r.slug,
            "city": r.city,
            "contact_phone": r.contact_phone,
        }
        for r in rows
        if not isinstance(r.notification_preferences, dict) or r.notification_preferences.get("is_active", True)
    ]


@router.get("/institutes/me", response_model=InstituteOut)
async def get_my_institute(
    ctx: AuthContext = Depends(require_permissions(PermissionCode.INSTITUTE_READ)),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == ctx.institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")
    return inst


@router.patch("/institutes/me", response_model=InstituteOut)
async def update_my_institute(
    payload: InstituteUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == ctx.institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")

    before = {"name": inst.name, "ip_allowlist_enabled": inst.ip_allowlist_enabled}
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(inst, field, value)

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="INSTITUTE_UPDATED",
        resource_type="institute",
        resource_id=inst.id,
        before_state=before,
        after_state=payload.model_dump(exclude_unset=True),
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(inst)
    return inst


@router.post("/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.COURSE_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    existing = (
        await db.execute(
            select(Course).where(Course.institute_id == ctx.institute_id, Course.code == payload.code.upper())
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(status_code=status.HTTP_409_CONFLICT, code="COURSE_CODE_EXISTS", message="Course code already exists.")

    course = Course(
        institute_id=ctx.institute_id,
        title=payload.title.strip(),
        code=payload.code.upper().strip(),
        description=payload.description.strip(),
        duration_months=payload.duration_months,
        is_active=True,
    )
    db.add(course)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="COURSE_CREATED",
        resource_type="course",
        resource_id=course.id,
        after_state={"code": course.code, "title": course.title},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(course)
    return course


@router.get("/courses", response_model=list[CourseOut])
async def list_courses(
    active_only: bool = True,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    stmt = select(Course).where(Course.institute_id == ctx.institute_id)
    if active_only:
        stmt = stmt.where(Course.is_active.is_(True))
    return list((await db.execute(stmt.order_by(Course.created_at.desc()))).scalars().all())


@router.patch("/courses/{course_id}", response_model=CourseOut)
async def update_course(
    course_id: uuid.UUID,
    payload: CourseUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.COURSE_MANAGE)),
    db: AsyncSession = Depends(get_db),
):
    course = (
        await db.execute(select(Course).where(Course.id == course_id, Course.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if course is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="COURSE_NOT_FOUND", message="Course not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, field, value)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="COURSE_UPDATED",
        resource_type="course",
        resource_id=course.id,
        after_state=payload.model_dump(exclude_unset=True),
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(course)
    return course
