import stripe
from fastapi import APIRouter, Depends, Request, HTTPException, status
from fastapi.responses import JSONResponse
from database.session import get_db, AsyncSession
from core.config import config
import requests

router = APIRouter()


@router.get("/api/webhooks/rollbar/test-error")
async def test_rollbar_error():
    """
    Endpoint that deliberately throws an error to test Rollbar integration.
    This can be used to verify that error reporting is working correctly.
    """
    raise HTTPException(
        status_code=500,
        detail="This is a test error for Rollbar integration"
    )


@router.post("/api/webhooks/rollbar")
async def rollbar_webhook(request: Request):
    bot_token = config.TELEGRAM_BOT_TOKEN
    if not bot_token or config.ENVIRONMENT != 'production':
        return JSONResponse({ "received": False })
    
    body = await request.json()
    event_name = body.get("event_name")
    url = body.get("data", {}).get("url")
    environment = body.get("data", {}).get("item", {}).get("environment")
    message_text = f"Event: {event_name}\nURL: {url}" if event_name and url else ""

    if not message_text or environment != 'production':
        return JSONResponse({ "received": False })

    channel_id = '-1002245698023'
    url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
    payload = {
        'chat_id': channel_id,
        'text': message_text,
        'parse_mode': 'HTML',
        'disable_notification': True,
        'message_thread_id': 1399
    }
    response = requests.post(url, data=payload)

    return JSONResponse({ "received": True, "tg_status_code": response.status_code })