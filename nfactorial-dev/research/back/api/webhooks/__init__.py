from fastapi import APIRouter

from .clerk import router as clerk_router
from .payment import router as stripe_router
from .rollbar import router as rollbar_router

router = APIRouter()

router.include_router(clerk_router)
router.include_router(stripe_router)
router.include_router(rollbar_router)
