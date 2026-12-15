from fastapi import APIRouter

from app.api.v1 import admin_ops, app_version, auth, autopay, developer_ops, enquiries, institutes, parent_ops, payments, privacy_ops, security_ops

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(institutes.router)
api_router.include_router(enquiries.router)
api_router.include_router(admin_ops.router)
api_router.include_router(security_ops.router)
api_router.include_router(privacy_ops.router)
api_router.include_router(autopay.router)
api_router.include_router(payments.router)
api_router.include_router(parent_ops.router)
api_router.include_router(developer_ops.router)
api_router.include_router(app_version.router)
