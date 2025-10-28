from fastapi import APIRouter

from .actions import router as recruiter_router

router = APIRouter()

router.include_router(recruiter_router)
