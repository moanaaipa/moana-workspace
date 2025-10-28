from fastapi import APIRouter

from .actions import router as stripe_router

router = APIRouter()

router.include_router(stripe_router)
