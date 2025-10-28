from fastapi import APIRouter

from .actions import router as actions_router
from .websocket import router as websocket_router

router = APIRouter()

router.include_router(actions_router)
router.include_router(websocket_router)
