from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai,
    assistant,
    auth,
    contractors,
    devices,
    departments,
    finance,
    gis,
    data_import,
    health,
    officers,
    audit_logs,
    permissions,
    reference,
    reports,
    reviews,
    settings,
    inspections,
    notifications,
    roles,
    sync,
    tracking,
    users,
    works,
    water_jjm,
    weekly_camera,
)

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["assistant"])
api_router.include_router(departments.router, prefix="/departments", tags=["departments"])
api_router.include_router(water_jjm.router, prefix="/water-jjm", tags=["water-jjm"])
api_router.include_router(tracking.router, prefix="/tracking", tags=["tracking"])
api_router.include_router(weekly_camera.router, prefix="/weekly-camera", tags=["weekly-camera"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["audit-logs"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
api_router.include_router(data_import.router, prefix="/data-import", tags=["data-import"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["permissions"])
api_router.include_router(gis.router, prefix="/gis", tags=["gis"])
api_router.include_router(reference.router, tags=["reference"])
api_router.include_router(works.router, prefix="/works", tags=["works"])
api_router.include_router(contractors.router, prefix="/contractors", tags=["contractors"])
api_router.include_router(officers.router, prefix="/officers", tags=["officers"])
api_router.include_router(finance.router, prefix="/finance", tags=["finance"])
api_router.include_router(inspections.router, prefix="/inspections", tags=["inspections"])
api_router.include_router(devices.router, prefix="/devices", tags=["devices"])
api_router.include_router(sync.router, prefix="/sync", tags=["sync"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(reviews.router, prefix="/reviews", tags=["reviews"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
