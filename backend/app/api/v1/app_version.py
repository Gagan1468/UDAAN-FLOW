import uuid

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import AuditLog

router = APIRouter(prefix="/app", tags=["app-update"])


class AppVersionResponse(BaseModel):
    version_code: int
    version_name: str
    apk_url: str
    apk_sha256: str = ""
    release_notes: str
    force_update: bool


class AppErrorReportCreate(BaseModel):
    error_type: str = Field(default="APP_ERROR", max_length=40)
    error_message: str = Field(min_length=1, max_length=1000)
    stack_trace: str = Field(default="", max_length=8000)
    user_note: str = Field(default="", max_length=1000)
    screen_route: str = Field(default="", max_length=120)
    app_version: str = Field(default="", max_length=40)
    device_model: str = Field(default="", max_length=120)
    os_version: str = Field(default="", max_length=60)
    user_email: str = Field(default="", max_length=255)
    institute_id: str | None = Field(default=None, max_length=64)


@router.get("/version", response_model=AppVersionResponse)
async def get_latest_app_version() -> AppVersionResponse:
    """Return latest Android APK metadata for in-app auto-update checks."""
    settings = get_settings()
    return AppVersionResponse(
        version_code=settings.mobile_latest_version_code,
        version_name=settings.mobile_latest_version_name,
        apk_url=settings.mobile_apk_download_url,
        apk_sha256=settings.mobile_apk_sha256,
        release_notes=settings.mobile_release_notes,
        force_update=settings.mobile_force_update,
    )


@router.post("/report-error", status_code=status.HTTP_201_CREATED)
async def report_app_error(
    payload: AppErrorReportCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Store user-submitted crash or runtime error reports for the Developer Panel."""
    parsed_inst_id = None
    if payload.institute_id:
        try:
            parsed_inst_id = uuid.UUID(payload.institute_id)
        except ValueError:
            parsed_inst_id = None

    report_id = str(uuid.uuid4())
    row = AuditLog(
        institute_id=parsed_inst_id,
        actor_user_id=None,
        action="APP_ERROR_REPORT",
        resource_type="app_bug_report",
        resource_id=report_id,
        after_state={
            "error_type": payload.error_type.strip()[:40],
            "error_message": payload.error_message.strip()[:1000],
            "stack_trace": payload.stack_trace[:8000],
            "user_note": payload.user_note.strip()[:1000],
            "screen_route": payload.screen_route.strip()[:120],
            "app_version": payload.app_version.strip()[:40],
            "device_model": payload.device_model.strip()[:120],
            "os_version": payload.os_version.strip()[:60],
            "user_email": payload.user_email.strip()[:255],
            "status": "OPEN",
        },
        ip_address=request.client.host if request.client else "unknown",
    )
    db.add(row)
    await db.commit()
    return {"reported": True, "id": str(row.id)}
