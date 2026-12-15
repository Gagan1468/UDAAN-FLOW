from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(prefix="/app", tags=["app-update"])


class AppVersionResponse(BaseModel):
    version_code: int
    version_name: str
    apk_url: str
    release_notes: str
    force_update: bool


@router.get("/version", response_model=AppVersionResponse)
async def get_latest_app_version() -> AppVersionResponse:
    """Return latest Android APK metadata for in-app auto-update checks."""
    settings = get_settings()
    return AppVersionResponse(
        version_code=settings.mobile_latest_version_code,
        version_name=settings.mobile_latest_version_name,
        apk_url=settings.mobile_apk_download_url,
        release_notes=settings.mobile_release_notes,
        force_update=settings.mobile_force_update,
    )
