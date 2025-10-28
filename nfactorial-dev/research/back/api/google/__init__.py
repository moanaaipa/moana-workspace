from fastapi import APIRouter

from .actions import router as google_router

router = APIRouter()

router.include_router(google_router)
