from fastapi import APIRouter

from app.api.v1 import (
    admin,
    analytics,
    assistant,
    auth,
    bills,
    business,
    compare,
    complaints,
    jobs,
    platform,
    regulations,
    subscriptions,
    tax,
)

api_router = APIRouter()
api_router.include_router(platform.router)
api_router.include_router(auth.router)
api_router.include_router(bills.router)
api_router.include_router(jobs.router)
api_router.include_router(tax.router)
api_router.include_router(regulations.router)
api_router.include_router(complaints.router)
api_router.include_router(assistant.router)
api_router.include_router(compare.router)
api_router.include_router(analytics.router)
api_router.include_router(subscriptions.router)
api_router.include_router(business.router)
api_router.include_router(admin.router)
