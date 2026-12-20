import hmac
import re
import uuid

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.institutes import extract_institute_ui
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import RoleCode
from app.core.seed import seed_rbac
from app.core.security import hash_password
from app.models.entities import AuditLog, Enquiry, Institute, InstituteFeeAccount, Membership, Role, User
from app.schemas.common import StrictSchema
from app.schemas.domain import validate_upi_vpa

router = APIRouter(prefix="/developer", tags=["Developer Panel"])


def _require_developer(x_developer_key: str | None = Header(default=None, alias="X-Developer-Key")) -> None:
    settings = get_settings()
    if not settings.developer_panel_key:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="DEVELOPER_KEY_NOT_CONFIGURED",
            message="DEVELOPER_PANEL_KEY is not configured on the server.",
        )
    if not x_developer_key or not hmac.compare_digest(x_developer_key.strip(), settings.developer_panel_key):
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="INVALID_DEVELOPER_KEY",
            message="Invalid Developer Access Key.",
        )


class DeveloperInstituteCreate(StrictSchema):
    institute_name: str = Field(min_length=2, max_length=140)
    slug: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=80)
    contact_email: EmailStr
    contact_phone: str = Field(min_length=8, max_length=20)
    owner_full_name: str = Field(min_length=2, max_length=120)
    owner_email: EmailStr
    owner_password: str = Field(min_length=10, max_length=128)
    settlement_upi_vpa: str = Field(min_length=5, max_length=120)

    @field_validator("settlement_upi_vpa")
    @classmethod
    def _check_vpa(cls, v: str) -> str:
        return validate_upi_vpa(v)

    daily_fee_inr: float = Field(default=35.61, ge=1.0, le=10000.0)


@router.get("/institutes")
async def developer_list_institutes(
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    institutes = (await db.execute(select(Institute).order_by(Institute.created_at.desc()))).scalars().all()
    results = []
    for inst in institutes:
        fee = (
            await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == inst.id))
        ).scalar_one_or_none()
        student_count = (
            await db.execute(
                select(func.count(Membership.id))
                .join(Role, Role.id == Membership.role_id)
                .where(Membership.institute_id == inst.id, Role.code == RoleCode.STUDENT.value)
            )
        ).scalar_one()
        enquiry_count = (
            await db.execute(select(func.count(Enquiry.id)).where(Enquiry.institute_id == inst.id))
        ).scalar_one()
        prefs = inst.notification_preferences if isinstance(inst.notification_preferences, dict) else {}
        results.append(
            {
                "id": str(inst.id),
                "name": inst.name,
                "slug": inst.slug,
                "city": inst.city,
                "contact_email": inst.contact_email,
                "contact_phone": inst.contact_phone,
                "is_active": bool(prefs.get("is_active", True)),
                "daily_fee_inr": fee.daily_fee_inr if fee else 35.61,
                "settlement_upi_vpa": fee.settlement_upi_vpa if fee else "",
                "student_count": student_count,
                "enquiry_count": enquiry_count,
                "created_at": inst.created_at.isoformat(),
            }
        )
    return results


@router.post("/institutes", status_code=status.HTTP_201_CREATED)
async def developer_create_institute(
    payload: DeveloperInstituteCreate,
    request: Request,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    await seed_rbac(db)
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", payload.slug.strip().lower()).strip("-")
    if len(clean_slug) < 2:
        raise AppError(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, code="INVALID_SLUG", message="Slug must have at least 2 alphanumeric chars.")

    dup_inst = (await db.execute(select(Institute).where(Institute.slug == clean_slug))).scalar_one_or_none()
    if dup_inst is not None:
        raise AppError(status_code=status.HTTP_409_CONFLICT, code="SLUG_EXISTS", message="Institute slug already exists.")

    owner_email = payload.owner_email.lower()
    dup_user = (await db.execute(select(User).where(User.email == owner_email))).scalar_one_or_none()
    if dup_user is not None:
        raise AppError(status_code=status.HTTP_409_CONFLICT, code="OWNER_EMAIL_EXISTS", message="Owner email is already registered.")

    inst = Institute(
        name=payload.institute_name.strip(),
        slug=clean_slug,
        city=payload.city.strip(),
        contact_email=payload.contact_email.lower(),
        contact_phone=payload.contact_phone.strip(),
    )
    db.add(inst)
    await db.flush()

    db.add(
        InstituteFeeAccount(
            institute_id=inst.id,
            settlement_upi_vpa=payload.settlement_upi_vpa.strip(),
            account_holder_name=payload.institute_name.strip(),
            bank_ifsc="",
            account_last4="0000",
            daily_fee_inr=round(payload.daily_fee_inr, 2),
            autopay_enabled=True,
        )
    )

    owner = User(
        email=owner_email,
        phone=payload.contact_phone.strip(),
        full_name=payload.owner_full_name.strip(),
        password_hash=hash_password(payload.owner_password),
        is_verified=True,
        mfa_enabled=False,
    )
    db.add(owner)
    await db.flush()

    role = (await db.execute(select(Role).where(Role.code == RoleCode.INSTITUTE_OWNER.value))).scalar_one()
    db.add(Membership(institute_id=inst.id, user_id=owner.id, role_id=role.id, status="ACTIVE"))

    await write_audit_log(
        db,
        institute_id=inst.id,
        actor_user_id=owner.id,
        action="DEVELOPER_INSTITUTE_CREATED",
        resource_type="institute",
        resource_id=inst.id,
        after_state={"name": inst.name, "slug": inst.slug, "owner_email": owner_email},
    )
    await db.commit()
    return {
        "id": str(inst.id),
        "name": inst.name,
        "slug": inst.slug,
        "city": inst.city,
        "owner_email": owner_email,
    }


class InstituteUiUpdate(StrictSchema):
    brand_title: str = Field(default="", max_length=80)
    welcome_banner: str = Field(default="", max_length=220)
    accent_hex: str = Field(default="#2563EB", pattern=r"^#[0-9A-Fa-f]{6}$")
    hero_badge: str = Field(default="", max_length=60)
    custom_notice: str = Field(default="", max_length=320)
    custom_cta_label: str = Field(default="", max_length=50)
    custom_cta_url: str = Field(default="", max_length=300)
    show_courses: bool = True
    show_demos: bool = True
    show_autopay: bool = True


@router.get("/institutes/{institute_id}")
async def developer_get_institute(
    institute_id: uuid.UUID,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")
    fee = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == inst.id))
    ).scalar_one_or_none()
    return {
        "id": str(inst.id),
        "name": inst.name,
        "slug": inst.slug,
        "city": inst.city,
        "contact_email": inst.contact_email,
        "contact_phone": inst.contact_phone,
        "daily_fee_inr": fee.daily_fee_inr if fee else 35.61,
        "settlement_upi_vpa": fee.settlement_upi_vpa if fee else "",
        "ui_config": extract_institute_ui(inst),
    }


@router.put("/institutes/{institute_id}/ui")
async def developer_update_institute_ui(
    institute_id: uuid.UUID,
    payload: InstituteUiUpdate,
    request: Request,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")

    prefs = dict(inst.notification_preferences) if isinstance(inst.notification_preferences, dict) else {}
    prefs["ui_config"] = payload.model_dump()
    inst.notification_preferences = prefs

    await write_audit_log(
        db,
        institute_id=inst.id,
        actor_user_id=None,
        action="DEVELOPER_INSTITUTE_UI_UPDATED",
        resource_type="institute",
        resource_id=inst.id,
        after_state=prefs["ui_config"],
        ip_address=request.client.host if request.client else "",
    )
    await db.commit()
    return {"institute_id": str(inst.id), "ui_config": extract_institute_ui(inst)}


class InstituteStatusUpdate(StrictSchema):
    is_active: bool


@router.patch("/institutes/{institute_id}/status")
async def developer_toggle_institute_status(
    institute_id: uuid.UUID,
    payload: InstituteStatusUpdate,
    request: Request,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")

    prefs = dict(inst.notification_preferences) if isinstance(inst.notification_preferences, dict) else {}
    prefs["is_active"] = payload.is_active
    inst.notification_preferences = prefs

    await write_audit_log(
        db,
        institute_id=inst.id,
        actor_user_id=None,
        action="DEVELOPER_INSTITUTE_STATUS_UPDATED",
        resource_type="institute",
        resource_id=inst.id,
        after_state={"is_active": payload.is_active},
        ip_address=request.client.host if request.client else "",
    )
    await db.commit()
    return {"id": str(inst.id), "is_active": payload.is_active}


@router.delete("/institutes/{institute_id}")
async def developer_delete_institute(
    institute_id: uuid.UUID,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    inst = (await db.execute(select(Institute).where(Institute.id == institute_id))).scalar_one_or_none()
    if inst is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="INSTITUTE_NOT_FOUND", message="Institute not found.")
    await db.delete(inst)
    await db.commit()
    return {"deleted": True, "id": str(institute_id)}


class ErrorReportStatusUpdate(StrictSchema):
    status: str = Field(pattern="^(OPEN|RESOLVED)$")


@router.get("/error-reports")
async def developer_list_error_reports(
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.action == "APP_ERROR_REPORT")
            .order_by(AuditLog.created_at.desc())
            .limit(100)
        )
    ).scalars().all()
    results = []
    for r in rows:
        data = r.after_state if isinstance(r.after_state, dict) else {}
        results.append(
            {
                "id": str(r.id),
                "institute_id": str(r.institute_id) if r.institute_id else None,
                "error_type": data.get("error_type", "APP_ERROR"),
                "error_message": data.get("error_message", ""),
                "stack_trace": data.get("stack_trace", ""),
                "user_note": data.get("user_note", ""),
                "screen_route": data.get("screen_route", ""),
                "app_version": data.get("app_version", ""),
                "device_model": data.get("device_model", ""),
                "os_version": data.get("os_version", ""),
                "user_email": data.get("user_email", ""),
                "status": data.get("status", "OPEN"),
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat(),
            }
        )
    return results


@router.patch("/error-reports/{report_id}")
async def developer_update_error_report_status(
    report_id: uuid.UUID,
    payload: ErrorReportStatusUpdate,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(AuditLog).where(AuditLog.id == report_id, AuditLog.action == "APP_ERROR_REPORT")
        )
    ).scalar_one_or_none()
    if row is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="REPORT_NOT_FOUND", message="Error report not found.")
    data = dict(row.after_state) if isinstance(row.after_state, dict) else {}
    data["status"] = payload.status
    row.after_state = data
    await db.commit()
    return {"id": str(row.id), "status": payload.status}


@router.delete("/error-reports/{report_id}")
async def developer_delete_error_report(
    report_id: uuid.UUID,
    _: None = Depends(_require_developer),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(AuditLog).where(AuditLog.id == report_id, AuditLog.action == "APP_ERROR_REPORT")
        )
    ).scalar_one_or_none()
    if row is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="REPORT_NOT_FOUND", message="Error report not found.")
    await db.delete(row)
    await db.commit()
    return {"deleted": True, "id": str(report_id)}
