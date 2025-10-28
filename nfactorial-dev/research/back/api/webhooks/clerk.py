from datetime import datetime, timedelta, timezone
import uuid
from fastapi import APIRouter, Request, Header, HTTPException, Response, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from svix.webhooks import Webhook, WebhookVerificationError
from database.session import get_db
from core.config import config
from models import User
from core.posthog_log import posthog_log as posthog
from models.usage import Usage

router = APIRouter()

# Ensure the webhook secret is provided
if not config.CLERK_WEBHOOK_SECRET:
    raise RuntimeError("Please add WEBHOOK_SECRET from Clerk Dashboard to .env or .env.local")

class UserJSON(BaseModel):
    id: str
    email_addresses: list[dict]

class WebhookEvent(BaseModel):
    type: str
    data: dict

@router.post("/api/webhooks/clerk")
async def handle_webhook(
    request: Request,
    svix_id: str = Header(None),
    svix_timestamp: str = Header(None),
    svix_signature: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    if not all([svix_id, svix_timestamp, svix_signature]):
        raise HTTPException(status_code=400, detail="Missing svix headers")

    body = await request.body()
    wh = Webhook(config.CLERK_WEBHOOK_SECRET)

    try:
        evt = wh.verify(
            body.decode(),
            {
                "svix-id": svix_id,
                "svix-timestamp": svix_timestamp,
                "svix-signature": svix_signature,
            },
        )
    except WebhookVerificationError as err:
        print(f"Error verifying webhook: {err}")
        raise HTTPException(status_code=400, detail="Error verifying webhook")

    event = WebhookEvent(**evt)

    if event.type == "user.created":
        data = UserJSON(**event.data)
        email = data.email_addresses[0].get("email_address") if data.email_addresses else None
        clerk_id = data.id

        if not email or not clerk_id:
            posthog.capture("webhook", "User Creation Failed", {
                "reason": "Missing email or clerk ID"
            })
            raise HTTPException(status_code=400, detail="Missing email or clerk ID")

        # Check if the user already exists in the database
        existing_user = (
            (await db.execute(select(User).filter_by(email=email)))
            .scalars()
            .first()
        )
        if existing_user:
            posthog.capture(existing_user.id, 'user_signed_in')
            return Response(content="User already exists", status_code=200)

        # Save new user to the database
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            clerk_user_id=clerk_id
        )
        db.add(user)
        
        await db.commit()

        posthog.capture(user.id, 'New User Signed Up', {
            "email": email,
        })

        return Response(content="User created successfully", status_code=200)

    else:
        return Response(content=f"Event {event.type} not supported", status_code=200)
