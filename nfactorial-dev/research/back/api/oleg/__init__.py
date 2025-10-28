from fastapi import APIRouter

from .actions import router as oleg_router

router = APIRouter()

router.include_router(oleg_router)
