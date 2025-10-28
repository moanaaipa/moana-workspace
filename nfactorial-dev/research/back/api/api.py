from fastapi.responses import JSONResponse, RedirectResponse
from fastapi import HTTPException

import rollbar
from rollbar.contrib.fastapi import ReporterMiddleware as RollbarMiddleware
from core.config import config

if config.APP_MODE == 'fastapi':
    rollbar.init(config.ROLLBAR_FASTAPI_TOKEN, environment=config.ENVIRONMENT, handler='async')

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
import nest_asyncio
# from lmnr import Laminar
# Laminar.initialize(project_api_key=config.LMNR_API_KEY)

app = FastAPI()

if config.APP_MODE == 'fastapi':
    app.add_middleware(RollbarMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code >= 500 and config.APP_MODE == 'fastapi':
        rollbar.report_message(f"HTTPException: {exc.detail}", "error", extra_data={"status_code": exc.status_code})
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

from api.agent_routers import router as agents_router
from api.google import router as google_router
from api.webhooks import router as webhooks_router
from api.stripe_routers import router as stripe_router
from api.pitch_deck import router as pitch_deck_router
from api.mctube import router as mctube_router
from api.budget import router as budget_router
from api.audit_review import router as audit_review_router
from api.categorizer import router as categorizer_router
from api.zarina import router as zarina_router
from api.calls import router as calls_router
from api.recruiter import router as recruiter_router
from api.amo import router as amo_router
from api.google_calls import router as google_calls
from api.oleg import router as oleg_router

@app.on_event("startup")
async def startup_event():
    pass
    # await init_db()  # Database initialization to create new tables

@app.get("/redirect")
async def redirect(to: str = Query(..., description="URL to redirect to")):
    return RedirectResponse(url=to)

app.include_router(agents_router)
app.include_router(webhooks_router)
app.include_router(stripe_router)

app.include_router(pitch_deck_router)
app.include_router(google_router)
app.include_router(mctube_router)
app.include_router(budget_router)
app.include_router(audit_review_router)
app.include_router(categorizer_router)
app.include_router(zarina_router)
app.include_router(calls_router)
app.include_router(recruiter_router)
app.include_router(amo_router)
app.include_router(google_calls)
app.include_router(oleg_router)

nest_asyncio.apply()
