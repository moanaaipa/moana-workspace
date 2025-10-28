from fastapi import APIRouter

from .actions import router as amo_router

router = APIRouter()

router.include_router(amo_router)
